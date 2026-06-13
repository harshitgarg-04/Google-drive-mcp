import os
import io

from mcp.server.fastmcp import FastMCP

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import (
    MediaFileUpload,
    MediaIoBaseDownload
)

# ==================================================
# MCP SERVER
# ==================================================

mcp = FastMCP("Google Drive MCP")

# ==================================================
# GOOGLE DRIVE CONFIG
# ==================================================

SCOPES = [
    "https://www.googleapis.com/auth/drive"
]

BASE_DIR = "C:\\Users\\my pc\\Desktop\\google_drive_mcp"
TOKEN_FILE = os.path.join(BASE_DIR, "token.json")
CREDENTIALS_FILE = os.path.join(BASE_DIR, "credentials.json")

# ==================================================
# AUTHENTICATION
# ==================================================

def get_drive_service():

    creds = None

    # Load existing token
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(
            TOKEN_FILE,
            SCOPES
        )

    # Refresh expired token
    if creds and creds.expired and creds.refresh_token:
        print("Refreshing token...")
        creds.refresh(Request())

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    # First-time login
    if not creds or not creds.valid:

        print("Opening Google Login Page...")

        flow = InstalledAppFlow.from_client_secrets_file(
            CREDENTIALS_FILE,
            SCOPES
        )

        creds = flow.run_local_server(
            host="localhost",
            port=0,
            open_browser=True
        )

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

        print("Login Successful")

    service = build(
        "drive",
        "v3",
        credentials=creds
    )

    return service


# ==================================================
# TOOL 1 - LIST FILES
# ==================================================

@mcp.tool()
def list_drive_files():

    """
    List first 20 files from Google Drive
    """

    service = get_drive_service()

    results = service.files().list(
        pageSize=20,
        fields="files(id,name)"
    ).execute()

    files = results.get("files", [])

    if not files:
        return "No files found"

    output = []

    for file in files:
        output.append(
            f"Name: {file['name']} | ID: {file['id']}"
        )

    return "\n".join(output)


# ==================================================
# TOOL 2 - UPLOAD FILE
# ==================================================

@mcp.tool()
def upload_file(file_path: str):

    """
    Upload a file to Google Drive
    """

    if not os.path.exists(file_path):
        return f"File not found: {file_path}"

    service = get_drive_service()

    metadata = {
        "name": os.path.basename(file_path)
    }

    media = MediaFileUpload(
        file_path,
        resumable=True
    )

    uploaded_file = service.files().create(
        body=metadata,
        media_body=media,
        fields="id,name"
    ).execute()

    return (
        f"Uploaded Successfully\n"
        f"Name: {uploaded_file['name']}\n"
        f"ID: {uploaded_file['id']}"
    )


# ==================================================
# TOOL 3 - DOWNLOAD FILE
# ==================================================

@mcp.tool()
def download_file(
    file_id: str,
    output_path: str
):

    """
    Download a file from Google Drive
    """

    service = get_drive_service()

    request = service.files().get_media(
        fileId=file_id
    )

    fh = io.FileIO(
        output_path,
        "wb"
    )

    downloader = MediaIoBaseDownload(
        fh,
        request
    )

    done = False

    while not done:
        status, done = downloader.next_chunk()

    return (
        f"Downloaded Successfully\n"
        f"Saved As: {output_path}"
    )


# ==================================================
# TOOL 4 - FILE DETAILS
# ==================================================

@mcp.tool()
def get_file_details(file_id: str):

    """
    Get Google Drive file details
    """

    service = get_drive_service()

    file = service.files().get(
        fileId=file_id,
        fields="id,name,mimeType,size"
    ).execute()

    return str(file)


# ==================================================
# START SERVER
# ==================================================

if __name__ == "__main__":

    print("Testing Google Drive Authentication...")

    try:
        get_drive_service()
        print("Google Drive Connected Successfully")
    except Exception as e:
        print(f"Authentication Error: {e}")

    print("Starting MCP Server...")

    mcp.run()
