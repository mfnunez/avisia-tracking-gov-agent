"""OAuth 2.0 authentication handler using GCP Secret Manager"""
import json
from typing import Optional
from pathlib import Path

import streamlit as st
from google.cloud import secretmanager
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from loguru import logger

from config.settings import settings


class OAuthHandler:
    """Handle OAuth 2.0 authentication flow with GCP"""

    def __init__(self, use_local_file: bool = False):
        """
        Initialize OAuth handler with credentials

        Args:
            use_local_file: If True, use local client_secret.json instead of Secret Manager
        """
        self.project_id = settings.google_cloud_project
        self.secret_name = settings.oauth_client_secret_name
        self.redirect_uri = settings.oauth_redirect_uri
        self.scopes = settings.oauth_scopes
        self.use_local_file = use_local_file

        # Get OAuth credentials (Secret Manager or local file)
        self.client_config = self._get_client_config()

    def _get_client_config(self) -> dict:
        """
        Retrieve OAuth client configuration from Secret Manager OR local file

        Priority:
        1. If use_local_file=True, read from client_secret.json
        2. Try Secret Manager (production)
        3. Fallback to local file if Secret Manager fails (development)

        Returns:
            Client configuration dict
        """
        # Option 1: Explicit local file usage
        if self.use_local_file:
            logger.info("Using local client_secret.json (development mode)")
            return self._load_local_client_config()

        # Option 2: Try Secret Manager first (production)
        try:
            client = secretmanager.SecretManagerServiceClient()
            name = f"projects/{self.project_id}/secrets/{self.secret_name}/versions/latest"

            response = client.access_secret_version(request={"name": name})
            secret_data = response.payload.data.decode("UTF-8")

            config = json.loads(secret_data)
            logger.info("Successfully retrieved OAuth credentials from Secret Manager")

            return config

        except Exception as e:
            logger.warning(f"Failed to retrieve from Secret Manager: {e}")
            logger.info("Falling back to local client_secret.json file")

            # Option 3: Fallback to local file
            try:
                return self._load_local_client_config()
            except Exception as local_error:
                logger.error(f"Failed to load local credentials: {local_error}")
                raise Exception(
                    "Could not load OAuth credentials from Secret Manager or local file. "
                    "Please ensure either:\n"
                    "1. Secret Manager has oauth-client-credentials secret, OR\n"
                    "2. client_secret.json exists in project root"
                )

    def _load_local_client_config(self) -> dict:
        """
        Load OAuth credentials from local client_secret.json file

        Returns:
            Client configuration dict
        """
        # Look for client_secret.json in project root
        client_secret_path = Path("client_secret.json")

        if not client_secret_path.exists():
            raise FileNotFoundError(
                f"client_secret.json not found at: {client_secret_path.absolute()}\n"
                "Download it from Google Cloud Console and place it in the project root."
            )

        with open(client_secret_path, 'r') as f:
            config = json.load(f)

        logger.info(f"Loaded OAuth credentials from: {client_secret_path.absolute()}")
        return config

    def create_flow(self) -> Flow:
        """
        Create OAuth 2.0 flow

        Returns:
            Configured Flow object
        """
        flow = Flow.from_client_config(
            client_config=self.client_config,
            scopes=self.scopes,
            redirect_uri=self.redirect_uri
        )
        return flow

    def get_authorization_url(self) -> tuple[str, str]:
        """
        Generate authorization URL

        Returns:
            Tuple of (authorization_url, state)
        """
        flow = self.create_flow()
        auth_url, state = flow.authorization_url(
            access_type="offline",
            # Don't include previously granted scopes to avoid scope mismatch
            include_granted_scopes="false",
            prompt="consent"
        )

        logger.info("Generated authorization URL")
        return auth_url, state

    def exchange_code_for_token(self, code: str, state: str) -> Credentials:
        """
        Exchange authorization code for access token

        Args:
            code: Authorization code from callback
            state: State parameter for CSRF protection

        Returns:
            User credentials
        """
        try:
            # Recreate flow with current redirect URI
            flow = Flow.from_client_config(
                client_config=self.client_config,
                scopes=self.scopes,
                redirect_uri=self.redirect_uri
            )

            # Fetch token from authorization server
            # Use current URL as base (will extract code from query params)
            flow.fetch_token(code=code)

            credentials = flow.credentials
            logger.info("Successfully exchanged code for token")

            return credentials

        except Exception as e:
            logger.error(f"Failed to exchange code for token: {e}")
            # Provide more helpful error message
            if "Scope has changed" in str(e):
                logger.warning(
                    "Scope mismatch detected. This can happen if:\n"
                    "1. You previously authorized this app with different scopes\n"
                    "2. Your OAuth client has pre-configured scopes\n"
                    "Try revoking app access at: https://myaccount.google.com/permissions"
                )
            raise

    def refresh_credentials(self, credentials: Credentials) -> Credentials:
        """
        Refresh expired credentials

        Args:
            credentials: Expired credentials

        Returns:
            Refreshed credentials
        """
        try:
            if credentials.expired and credentials.refresh_token:
                credentials.refresh(Request())
                logger.info("Successfully refreshed credentials")

            return credentials

        except Exception as e:
            logger.error(f"Failed to refresh credentials: {e}")
            raise

    def get_user_info(self, credentials: Credentials) -> dict:
        """
        Get user information from credentials

        Args:
            credentials: User credentials

        Returns:
            User info dict with email, name, etc.
        """
        try:
            from googleapiclient.discovery import build

            service = build("oauth2", "v2", credentials=credentials)
            user_info = service.userinfo().get().execute()

            logger.info(f"Retrieved user info for: {user_info.get('email')}")
            return user_info

        except Exception as e:
            logger.error(f"Failed to get user info: {e}")
            raise


# Helper functions for Streamlit integration

def get_auth_url() -> tuple[str, str]:
    """
    Get OAuth authorization URL (Streamlit helper)

    Returns:
        Tuple of (auth_url, state)
    """
    handler = OAuthHandler()
    return handler.get_authorization_url()


def handle_oauth_callback(code: str, state: str) -> Optional[dict]:
    """
    Handle OAuth callback (Streamlit helper)

    Args:
        code: Authorization code
        state: State parameter

    Returns:
        User info dict if successful, None otherwise
    """
    try:
        handler = OAuthHandler()
        credentials = handler.exchange_code_for_token(code, state)

        # Store credentials in session
        st.session_state["credentials"] = credentials
        st.session_state["credentials_dict"] = {
            "token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "token_uri": credentials.token_uri,
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "scopes": credentials.scopes
        }

        # Get user info
        user_info = handler.get_user_info(credentials)
        st.session_state["user_info"] = user_info

        return user_info

    except Exception as e:
        logger.error(f"OAuth callback failed: {e}")
        return None


def is_authenticated() -> bool:
    """
    Check if user is authenticated (Streamlit helper)

    Returns:
        True if authenticated
    """
    return "credentials" in st.session_state and "user_info" in st.session_state


def get_current_user() -> Optional[dict]:
    """
    Get current authenticated user (Streamlit helper)

    Returns:
        User info dict or None
    """
    return st.session_state.get("user_info")


def logout():
    """Logout current user (Streamlit helper)"""
    if "credentials" in st.session_state:
        del st.session_state["credentials"]
    if "credentials_dict" in st.session_state:
        del st.session_state["credentials_dict"]
    if "user_info" in st.session_state:
        del st.session_state["user_info"]

    logger.info("User logged out")
