"""
Static HTML pages for App Store requirements.
- /support - User support and FAQ page
- /privacy - Privacy policy page
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["pages"])

# Design tokens matching Zia iOS app
STYLES = """
<style>
    :root {
        --primary: #374151;
        --accent: #3B82F6;
        --bg-primary: #FFFFFF;
        --bg-surface: #F7F7FA;
        --text-primary: #111827;
        --text-secondary: #6B7280;
        --border: #E5E7EB;
        --success: #10B981;
        --purple: #8B5CF6;
        --radius: 12px;
    }

    * {
        box-sizing: border-box;
        margin: 0;
        padding: 0;
    }

    body {
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
        background-color: var(--bg-surface);
        color: var(--text-primary);
        line-height: 1.6;
        -webkit-font-smoothing: antialiased;
    }

    .container {
        max-width: 680px;
        margin: 0 auto;
        padding: 24px 16px;
    }

    header {
        text-align: center;
        padding: 32px 0;
    }

    .logo {
        font-size: 48px;
        margin-bottom: 8px;
    }

    h1 {
        font-size: 28px;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 8px;
    }

    .tagline {
        color: var(--text-secondary);
        font-size: 16px;
    }

    .card {
        background: var(--bg-primary);
        border-radius: var(--radius);
        padding: 24px;
        margin-bottom: 16px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }

    h2 {
        font-size: 20px;
        font-weight: 600;
        color: var(--text-primary);
        margin-bottom: 16px;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    h3 {
        font-size: 16px;
        font-weight: 600;
        color: var(--text-primary);
        margin: 16px 0 8px 0;
    }

    p {
        color: var(--text-secondary);
        margin-bottom: 12px;
    }

    ul {
        list-style: none;
        padding: 0;
    }

    li {
        padding: 8px 0;
        color: var(--text-secondary);
        display: flex;
        align-items: flex-start;
        gap: 12px;
    }

    li .icon {
        font-size: 20px;
        flex-shrink: 0;
    }

    .feature-list li {
        padding: 12px 0;
        border-bottom: 1px solid var(--border);
    }

    .feature-list li:last-child {
        border-bottom: none;
    }

    .faq-item {
        border-bottom: 1px solid var(--border);
        padding: 16px 0;
    }

    .faq-item:last-child {
        border-bottom: none;
    }

    .faq-question {
        font-weight: 600;
        color: var(--text-primary);
        margin-bottom: 8px;
    }

    .faq-answer {
        color: var(--text-secondary);
    }

    .contact-email {
        display: inline-block;
        background: var(--accent);
        color: white;
        padding: 12px 24px;
        border-radius: var(--radius);
        text-decoration: none;
        font-weight: 500;
        margin-top: 8px;
    }

    .contact-email:hover {
        opacity: 0.9;
    }

    footer {
        text-align: center;
        padding: 32px 0;
        color: var(--text-secondary);
        font-size: 14px;
    }

    .legal-section {
        margin-bottom: 24px;
    }

    .legal-section:last-child {
        margin-bottom: 0;
    }

    .legal-section p {
        margin-bottom: 8px;
    }

    .legal-section ul {
        margin-left: 24px;
        list-style: disc;
    }

    .legal-section li {
        display: list-item;
        padding: 4px 0;
    }

    .updated-date {
        background: var(--bg-surface);
        padding: 12px 16px;
        border-radius: var(--radius);
        font-size: 14px;
        color: var(--text-secondary);
        margin-bottom: 24px;
    }

    @media (max-width: 480px) {
        .container {
            padding: 16px 12px;
        }

        h1 {
            font-size: 24px;
        }

        .card {
            padding: 16px;
        }
    }
</style>
"""

SUPPORT_HTML = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Zia Support - AI-Powered Family Assistant</title>
    <meta name="description" content="Get help with Zia, your AI-powered family planning assistant. Find answers to common questions about meal planning, bedtime routines, and more.">
    {STYLES}
</head>
<body>
    <div class="container">
        <header>
            <div class="logo">👨‍👩‍👧‍👦</div>
            <h1>Zia Support</h1>
            <p class="tagline">AI-Powered Family Assistant</p>
        </header>

        <div class="card">
            <h2>📧 Contact Us</h2>
            <p>Have a question or need help? We're here to assist you.</p>
            <a href="mailto:support@parentingassistant.com" class="contact-email">
                Email Support
            </a>
        </div>

        <div class="card">
            <h2>✨ App Features</h2>
            <ul class="feature-list">
                <li>
                    <span class="icon">🍽️</span>
                    <div>
                        <strong>AI Meal Planning</strong><br>
                        Get personalized meal plans with automatic grocery lists tailored to your family's preferences and dietary needs.
                    </div>
                </li>
                <li>
                    <span class="icon">🌙</span>
                    <div>
                        <strong>Bedtime Routine Builder</strong><br>
                        Create age-appropriate bedtime routines with Run Mode to guide you through each step.
                    </div>
                </li>
                <li>
                    <span class="icon">📋</span>
                    <div>
                        <strong>Family Chore Scheduling</strong><br>
                        Generate weekly chore charts distributed fairly among family members.
                    </div>
                </li>
                <li>
                    <span class="icon">🛒</span>
                    <div>
                        <strong>Smart Pantry Management</strong><br>
                        Track pantry items and get meal suggestions based on what you have.
                    </div>
                </li>
                <li>
                    <span class="icon">📅</span>
                    <div>
                        <strong>Calendar Integration</strong><br>
                        Add meal plans, routines, and chores directly to your calendar.
                    </div>
                </li>
                <li>
                    <span class="icon">🔔</span>
                    <div>
                        <strong>Smart Reminders</strong><br>
                        Get timely notifications for bedtime routines, meal prep, and more.
                    </div>
                </li>
            </ul>
        </div>

        <div class="card">
            <h2>❓ Frequently Asked Questions</h2>

            <div class="faq-item">
                <p class="faq-question">How does AI meal planning work?</p>
                <p class="faq-answer">Zia uses advanced AI to generate personalized meal plans based on your family's size, ages, dietary restrictions, and cuisine preferences. Just tell Zia what you're looking for, and it will create a complete meal plan with recipes and a grocery list.</p>
            </div>

            <div class="faq-item">
                <p class="faq-question">Is my family's data private?</p>
                <p class="faq-answer">Yes! We take privacy seriously. Your family profile and preferences are securely stored and never sold to third parties. We use data to provide and operate the service, including personalization, shared household features, and diagnostics. See our <a href="/privacy">Privacy Policy</a> for details.</p>
            </div>

            <div class="faq-item">
                <p class="faq-question">How do I update my family profile?</p>
                <p class="faq-answer">Go to Settings in the app, then tap "Family Profile." You can add or remove family members, update ages, and modify dietary restrictions at any time.</p>
            </div>

            <div class="faq-item">
                <p class="faq-question">Does the app work offline?</p>
                <p class="faq-answer">Saved meal plans, routines, and chore charts are available offline. However, generating new AI content requires an internet connection.</p>
            </div>

            <div class="faq-item">
                <p class="faq-question">How do I use Siri with Zia?</p>
                <p class="faq-answer">Zia supports Siri Shortcuts! You can say things like "Hey Siri, what's for dinner?" or "Hey Siri, start bedtime routine" to quickly access features hands-free.</p>
            </div>

            <div class="faq-item">
                <p class="faq-question">How do I delete my account?</p>
                <p class="faq-answer">Go to Settings > Account > Delete Account. This will permanently remove all your data from our servers. You can also email us at support@parentingassistant.com for assistance.</p>
            </div>
        </div>

        <footer>
            <p>&copy; 2026 Zia. All rights reserved.</p>
            <p><a href="/privacy">Privacy Policy</a></p>
        </footer>
    </div>
</body>
</html>
"""


PRIVACY_HTML = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Privacy Policy - Zia</title>
    <meta name="description" content="Privacy Policy for Zia, the AI-powered family planning assistant. Learn how we collect, use, and protect your data.">
    {STYLES}
</head>
<body>
    <div class="container">
        <header>
            <div class="logo">🔒</div>
            <h1>Privacy Policy</h1>
            <p class="tagline">Zia - AI-Powered Family Assistant</p>
        </header>

        <div class="updated-date">
            <strong>Last Updated:</strong> October 29, 2026
        </div>

        <div class="card">
            <div class="legal-section">
                <h2>Introduction</h2>
                <p>Zia ("we," "our," or "us") is committed to protecting your privacy. This Privacy Policy explains how we collect, use, disclose, and safeguard your information when you use our mobile application.</p>
                <p>Please read this privacy policy carefully. By using Zia, you agree to the collection and use of information in accordance with this policy.</p>
            </div>
        </div>

        <div class="card">
            <div class="legal-section">
                <h2>Information We Collect</h2>

                <h3>Account Information</h3>
                <p>When you sign in with Apple or Google, we receive account information supplied by that service:</p>
                <ul>
                    <li>Your provider account identifier, used to recognize your account</li>
                    <li>Your name (if you choose to share it)</li>
                    <li>Your email address (if you choose to share it)</li>
                </ul>

                <h3>Family Profile Data</h3>
                <p>To personalize your experience, you may provide:</p>
                <ul>
                    <li>Family member names and ages</li>
                    <li>Dietary restrictions and food allergies</li>
                    <li>Cuisine preferences</li>
                    <li>Bedtime preferences</li>
                </ul>

                <h3>Generated Content</h3>
                <p>We store content you create and save:</p>
                <ul>
                    <li>Meal plans and recipes</li>
                    <li>Bedtime routines</li>
                    <li>Chore schedules</li>
                    <li>Pantry inventory</li>
                    <li>Grocery lists</li>
                </ul>

                <h3>Usage Data</h3>
                <p>We automatically collect:</p>
                <ul>
                    <li>App usage patterns and feature interactions</li>
                    <li>Device information (operating system, app version, device type)</li>
                    <li>Crash reports and performance data</li>
                </ul>
            </div>
        </div>

        <div class="card">
            <div class="legal-section">
                <h2>How We Use Your Information</h2>
                <p>We use your information to:</p>
                <ul>
                    <li>Personalize AI-generated meal plans, routines, and chores</li>
                    <li>Apply the dietary exclusions you provide to meal suggestions. Review ingredients and product labels before preparing food; suggestions do not guarantee allergy safety</li>
                    <li>Improve and optimize our AI recommendations</li>
                    <li>Send you relevant notifications and reminders</li>
                    <li>Provide customer support</li>
                    <li>Analyze app performance and fix issues</li>
                </ul>
                <p><strong>We do not:</strong></p>
                <ul>
                    <li>Sell your personal data to third parties</li>
                    <li>Use your data for advertising purposes</li>
                    <li>Make your family information public</li>
                </ul>
                <p>Members of a shared household can access shared plans, grocery trips, and other household content.</p>
            </div>
        </div>

        <div class="card">
            <div class="legal-section">
                <h2>Third-Party Services</h2>
                <p>We use the following third-party services to operate Zia:</p>

                <h3>Apple and Google Sign-In</h3>
                <p>We use Apple and Google to verify sign-in. Their privacy policies apply to information they process during authentication.</p>

                <h3>AI Services (Anthropic Claude & OpenAI)</h3>
                <p>Your prompts and family context are sent to AI services to generate personalized content. These services:</p>
                <ul>
                    <li>Handle submitted information under their applicable service terms and privacy policies</li>
                    <li>Process data securely with encryption</li>
                    <li>Are bound by their respective privacy policies</li>
                </ul>

                <h3>Usage Analytics and Error Monitoring</h3>
                <p>When enabled, providers including PostHog and Sentry process diagnostic and interaction data to help operate and improve the service.</p>

                <h3>Hosting and Database Services (Vercel and Neon)</h3>
                <p>The API runs on Vercel, and application data is stored in Neon Postgres. These providers process data to operate the service. The current backend and database are configured in the United States.</p>
            </div>
        </div>

        <div class="card">
            <div class="legal-section">
                <h2>Data Storage & Security</h2>
                <p>We implement appropriate security measures to protect your data:</p>
                <ul>
                    <li>All data is transmitted using TLS encryption (HTTPS)</li>
                    <li>Data is stored in secure, encrypted databases</li>
                    <li>Access to user data is restricted to authorized personnel</li>
                </ul>
                <p>While we strive to protect your information, no method of transmission over the internet is 100% secure. We cannot guarantee absolute security.</p>
            </div>
        </div>

        <div class="card">
            <div class="legal-section">
                <h2>Your Rights</h2>
                <p>You have the right to:</p>

                <h3>Access Your Data</h3>
                <p>View all data associated with your account in the app's Settings.</p>

                <h3>Export Your Data</h3>
                <p>Request a copy of your data by contacting support@parentingassistant.com.</p>

                <h3>Delete Your Account</h3>
                <p>Permanently delete your account and all associated data through Settings > Account > Delete Account, or by contacting us.</p>

                <h3>Opt-Out</h3>
                <p>You can disable notifications and limit data collection in your device settings.</p>
            </div>
        </div>

        <div class="card">
            <div class="legal-section">
                <h2>Children's Privacy</h2>
                <p>Zia is designed for parents and guardians. We do not knowingly collect personal information directly from children under 13. The family profile information you provide about your children is used solely to personalize age-appropriate content.</p>
            </div>
        </div>

        <div class="card">
            <div class="legal-section">
                <h2>Changes to This Policy</h2>
                <p>We may update this Privacy Policy from time to time. We will notify you of any changes by updating the "Last Updated" date and, for significant changes, through in-app notifications.</p>
            </div>
        </div>

        <div class="card">
            <div class="legal-section">
                <h2>Contact Us</h2>
                <p>If you have questions about this Privacy Policy or our data practices, please contact us:</p>
                <p><strong>Email:</strong> <a href="mailto:support@parentingassistant.com">support@parentingassistant.com</a></p>
            </div>
        </div>

        <footer>
            <p>&copy; 2026 Zia. All rights reserved.</p>
            <p><a href="/support">Support</a></p>
        </footer>
    </div>
</body>
</html>
"""


@router.get("/support", response_class=HTMLResponse)
async def support_page():
    """User support and FAQ page for App Store requirements."""
    return HTMLResponse(content=SUPPORT_HTML)


@router.get("/privacy", response_class=HTMLResponse)
async def privacy_page():
    """Privacy policy page for App Store requirements."""
    return HTMLResponse(content=PRIVACY_HTML)
