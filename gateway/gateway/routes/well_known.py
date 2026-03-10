"""Well-known endpoints for Apple Universal Links and web integrations.

M3.4: Serves the Apple App Site Association file needed for universal
links (e.g., /join/{code} invite links) and other well-known resources.
"""
import os
from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(tags=["well-known"])

# Apple team ID and bundle ID from environment (safe to expose publicly)
APPLE_TEAM_ID = os.getenv("APPLE_TEAM_ID", "TEAM_ID")
APPLE_BUNDLE_ID = os.getenv(
    "APPLE_BUNDLE_ID", "com.ParentingAssistant.ParentingAssistantiOS"
)


@router.get("/.well-known/apple-app-site-association")
def apple_app_site_association():
    """Serve Apple App Site Association for universal links.

    Required for iOS universal links to work. When a user taps a
    zia-app.com/join/{code} link, iOS checks this file to decide
    whether to open the app or the browser.
    """
    aasa = {
        "applinks": {
            "apps": [],
            "details": [
                {
                    "appID": f"{APPLE_TEAM_ID}.{APPLE_BUNDLE_ID}",
                    "paths": ["/join/*"],
                }
            ],
        },
        "webcredentials": {
            "apps": [f"{APPLE_TEAM_ID}.{APPLE_BUNDLE_ID}"]
        },
    }
    return JSONResponse(
        content=aasa,
        media_type="application/json",
    )
