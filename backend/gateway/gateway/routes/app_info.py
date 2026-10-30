"""Public app information endpoints for the landing page.

M3.4: Provides structured data the Next.js landing page can fetch
to stay in sync with the backend (version, store URLs, features, etc.).
"""
import os

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/app-info", tags=["app-info"])

APP_STORE_URL = os.getenv(
    "APP_STORE_URL",
    "https://apps.apple.com/app/zia-family-assistant/id6754940890",
)
APP_VERSION = os.getenv("APP_VERSION", "1.6")


class FeatureInfo(BaseModel):
    icon: str
    title: str
    description: str


class AppInfo(BaseModel):
    name: str
    tagline: str
    version: str
    app_store_url: str
    support_email: str
    features: list[FeatureInfo]


class LegalContent(BaseModel):
    title: str
    last_updated: str
    sections: list[dict]


@router.get("", response_model=AppInfo)
def get_app_info():
    """Public app metadata for the landing page.

    Returns structured info the Next.js site can use to render
    the hero section, feature cards, and download CTAs without
    hardcoding values.
    """
    return AppInfo(
        name="Zia",
        tagline="AI Plans Your Family's Week in Seconds",
        version=APP_VERSION,
        app_store_url=APP_STORE_URL,
        support_email="support@parentingassistant.com",
        features=[
            FeatureInfo(
                icon="🍽️",
                title="AI Meal Planning",
                description="Personalized meal plans with automatic grocery lists tailored to your family's preferences and dietary needs.",
            ),
            FeatureInfo(
                icon="🌙",
                title="Bedtime Routines",
                description="Age-appropriate bedtime routines with Run Mode to guide you through each step.",
            ),
            FeatureInfo(
                icon="🛒",
                title="Smart Grocery Lists",
                description="Interactive checklists organized by aisle. Check items off as you shop and auto-add to your pantry.",
            ),
            FeatureInfo(
                icon="📋",
                title="Chore Scheduling",
                description="Weekly chore charts distributed fairly among family members based on age and ability.",
            ),
            FeatureInfo(
                icon="👨‍👩‍👧‍👦",
                title="Family Sharing",
                description="Invite your partner to share meal plans, grocery lists, and routines in real time.",
            ),
            FeatureInfo(
                icon="🧠",
                title="Learns Your Family",
                description="Remembers preferences, allergies, and favorites to give better suggestions over time.",
            ),
        ],
    )


@router.get("/privacy", response_model=LegalContent)
def get_privacy_content():
    """Structured privacy policy content for the landing page.

    Returns JSON that the Next.js site can render with its own
    styling, instead of duplicating the legal text.
    """
    return LegalContent(
        title="Privacy Policy",
        last_updated="2026-10-29",
        sections=[
            {
                "heading": "Introduction",
                "body": 'Zia ("we," "our," or "us") is committed to protecting your privacy. This Privacy Policy explains how we collect, use, disclose, and safeguard your information when you use our mobile application.',
            },
            {
                "heading": "Information We Collect",
                "subsections": [
                    {
                        "title": "Account Information",
                        "body": "When you sign in with Apple or Google, we receive the provider account identifier and any name or email that service shares.",
                    },
                    {
                        "title": "Family Profile Data",
                        "body": "Family member names and ages, dietary restrictions, cuisine preferences, and bedtime preferences.",
                    },
                    {
                        "title": "Generated Content",
                        "body": "Meal plans, recipes, bedtime routines, chore schedules, pantry inventory, and grocery lists.",
                    },
                    {
                        "title": "Usage Data",
                        "body": "App usage patterns, device information, crash reports, and performance data.",
                    },
                ],
            },
            {
                "heading": "How We Use Your Information",
                "items": [
                    "Personalize AI-generated meal plans, routines, and chores",
                    "Apply your dietary exclusions to meal suggestions. Review ingredients and product labels; suggestions do not guarantee allergy safety",
                    "Improve AI recommendations",
                    "Send relevant notifications and reminders",
                    "Provide customer support",
                    "Analyze app performance",
                ],
                "body_after": "We do not sell your data or use it for advertising. Members of a shared household can access shared plans, grocery trips, and other household content.",
            },
            {
                "heading": "Third-Party Services",
                "subsections": [
                    {
                        "title": "Apple and Google Sign-In",
                        "body": "Used to verify sign-in under the authentication provider’s privacy policy.",
                    },
                    {
                        "title": "AI Services (Anthropic Claude & OpenAI)",
                        "body": "Prompts and relevant family context are sent to these providers to generate content, under their applicable service terms and privacy policies.",
                    },
                    {
                        "title": "Hosting and Database Services (Vercel and Neon)",
                        "body": "The API runs on Vercel and application data is stored in Neon Postgres. The current backend and database are configured in the United States.",
                    },
                    {
                        "title": "Usage Analytics and Error Monitoring",
                        "body": "When enabled, providers including PostHog and Sentry process diagnostic and interaction data to help operate and improve the service.",
                    },
                ],
            },
            {
                "heading": "Your Rights",
                "items": [
                    "Access your data via Settings",
                    "Export data by contacting support",
                    "Delete your account via Settings > Account > Delete Account",
                    "Opt out of notifications via device settings",
                ],
            },
            {
                "heading": "Children's Privacy",
                "body": "Zia is designed for parents and guardians. We do not collect information directly from children under 13.",
            },
            {
                "heading": "Contact Us",
                "body": "Email: support@parentingassistant.com",
            },
        ],
    )


@router.get("/support", response_model=LegalContent)
def get_support_content():
    """Structured support/FAQ content for the landing page."""
    return LegalContent(
        title="Support",
        last_updated="2026-10-29",
        sections=[
            {
                "heading": "Contact Us",
                "body": "Have a question or need help? Email us at support@parentingassistant.com.",
            },
            {
                "heading": "Frequently Asked Questions",
                "faq": [
                    {
                        "question": "How does AI meal planning work?",
                        "answer": "Zia uses advanced AI to generate personalized meal plans based on your family's size, ages, dietary restrictions, and cuisine preferences.",
                    },
                    {
                        "question": "Is my family's data private?",
                        "answer": "Yes! Your family profile and preferences are securely stored and never sold to third parties.",
                    },
                    {
                        "question": "How do I update my family profile?",
                        "answer": 'Go to Settings, then tap "Family Profile." You can add or remove family members, update ages, and modify dietary restrictions.',
                    },
                    {
                        "question": "Does the app work offline?",
                        "answer": "Saved plans and routines are available offline. Generating new AI content requires an internet connection.",
                    },
                    {
                        "question": "How do I delete my account?",
                        "answer": "Go to Settings > Account > Delete Account. This permanently removes all your data.",
                    },
                ],
            },
        ],
    )
