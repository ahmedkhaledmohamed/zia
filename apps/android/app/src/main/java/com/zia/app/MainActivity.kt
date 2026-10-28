package com.zia.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.*
import com.zia.app.domain.AppSession
import com.zia.app.domain.TokenRefreshManager
import com.zia.app.ui.auth.SignInScreen
import com.zia.app.ui.navigation.ZiaNavHost
import com.zia.app.ui.onboarding.OnboardingScreen
import com.zia.app.ui.theme.ZiaTheme
import dagger.hilt.android.AndroidEntryPoint
import javax.inject.Inject

@AndroidEntryPoint
class MainActivity : ComponentActivity() {

    @Inject lateinit var appSession: AppSession
    @Inject lateinit var tokenRefreshManager: TokenRefreshManager

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        setContent {
            ZiaTheme {
                val isAuthenticated by appSession.isAuthenticated.collectAsState()
                var showOnboarding by remember { mutableStateOf(!appSession.hasCompletedOnboarding) }

                when {
                    !isAuthenticated -> SignInScreen()
                    showOnboarding -> OnboardingScreen(
                        onComplete = { firstPlanChoice ->
                            showOnboarding = false
                            // TODO: Navigate to chat with firstPlanChoice pre-filled
                        }
                    )
                    else -> ZiaNavHost()
                }
            }
        }
    }

    override fun onResume() {
        super.onResume()
        tokenRefreshManager.start()
    }

    override fun onPause() {
        super.onPause()
        tokenRefreshManager.stop()
    }
}
