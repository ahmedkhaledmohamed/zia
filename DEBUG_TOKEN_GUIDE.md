# Debug: Getting AUTH_TOKEN for Production Testing

This guide explains how to extract your authentication token to test the production API deployment.

## 🎯 Why You Need This

After deploying Step 31 to production, you need an `AUTH_TOKEN` to test the personalized features:
- Profile loading with allergies
- Personalized meal planning
- Bedtime routine suggestions
- Memory writeback

## 📱 Method 1: Using the Debug View (Easiest)

1. **Build and run the iOS app in DEBUG mode**
   - Open `ParentingAssistant.xcodeproj` in Xcode
   - Select "Debug" build configuration
   - Run on simulator or device

2. **Sign in with Apple**
   - If not already signed in, sign in using Apple ID

3. **Navigate to Debug Token View**
   - Tap the **Profile** tab (bottom right)
   - Scroll down to the "About" section
   - Under the DEBUG section, tap **"Debug: Auth Token"**

4. **Copy the token**
   - Tap the **"Copy Token"** button
   - The JWT token is now in your clipboard

5. **Use the token for testing**
   ```bash
   cd gateway
   export AUTH_TOKEN="<paste-your-token-here>"
   ./test_production.sh production
   ```

## 🖥️ Method 2: Using Xcode Console

1. **Build and run the iOS app in DEBUG mode**

2. **Sign in with Apple**
   - Complete the Apple Sign-In flow

3. **Check the Xcode console**
   - Look for the printed token output:
   ```
   🔐 AUTH TOKEN RECEIVED
   ═══════════════════════════════════════════════════════════
   User ID: 1
   JWT Token:
   eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiw...
   ═══════════════════════════════════════════════════════════
   To use with production tests, run:
   export AUTH_TOKEN="eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
   ./test_production.sh production
   ═══════════════════════════════════════════════════════════
   ```

4. **Copy and use the token**
   - Copy the JWT token from the console
   - Export it and run tests as shown

## 🔍 Method 3: Print Current Token Anytime

If you're already signed in and want to print the current token:

1. In any Swift file during debugging, add:
   ```swift
   AppSession.shared.printAuthToken()
   ```

2. Run the app and check the Xcode console for the token output

## ✅ Using the Token

Once you have your `AUTH_TOKEN`, run the production tests:

```bash
cd /Users/ahmedm/Developer/ParentingAssistant/parenting-assistant-platform/gateway

# Set your token
export AUTH_TOKEN="your-jwt-token-here"

# Test production deployment
./test_production.sh production
```

This will test:
- ✅ Profile normalization with allergies
- ✅ **CRITICAL: Allergy safety** (no peanuts in meal suggestions)
- ✅ Meal personalization (Italian, vegetarian preferences)
- ✅ Routine personalization (bedtime timing)
- ✅ Memory writeback on artifact save

## 🔒 Security Notes

- **Only use DEBUG builds** - The token printing is wrapped in `#if DEBUG` and won't appear in release builds
- **Don't commit tokens** - Never commit actual tokens to git
- **Tokens expire** - JWT tokens expire after 24 hours by default
- **Production safety** - This is a development/testing tool only

## 🚨 Troubleshooting

**"Debug: Auth Token" not showing in Profile?**
- Make sure you're running a DEBUG build configuration
- The option only appears under `#if DEBUG`

**Token not printed to console?**
- Check you're viewing the correct Xcode console
- Make sure you completed the sign-in flow
- Look for the 🔐 emoji to find the output

**Token doesn't work with test script?**
- Check the token was copied completely (JWT tokens are long)
- Verify you're using the production API URL
- Check the token hasn't expired (24h lifetime)

## 📊 What the Tests Verify

The production test script (`test_production.sh`) verifies:

1. **Profile Loading** - Can retrieve and normalize user profile
2. **Allergy Safety** - CRITICAL test ensuring no allergens in suggestions
3. **Meal Personalization** - Respects cuisine preferences, diet style, allergies
4. **Routine Personalization** - Bedtime routines finish at specified times
5. **Memory Writeback** - Artifacts create corresponding memories

Expected output:
```
✅ All critical tests passed!
```

## 🎉 Next Steps

After successfully testing:
1. Monitor production for 24 hours
2. Check logs for any errors
3. Verify allergy safety with real users
4. Review performance metrics

See `DEPLOYMENT_MONITORING.md` for detailed monitoring guide.
