package com.zia.app

import android.os.Bundle
import com.zia.app.ui.onboarding.householdContextSaveExists
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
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
                val userId by appSession.userId.collectAsState()
                fun needsSetup() = !appSession.hasCompletedOnboarding ||
                    householdContextSaveExists(noBackupFilesDir, userId)
                var showOnboarding by remember(userId) { mutableStateOf(needsSetup()) }
                var initialMission by rememberSaveable { mutableStateOf<String?>(null) }
                LaunchedEffect(isAuthenticated, userId) {
                    showOnboarding = needsSetup()
                }

                when {
                    !isAuthenticated -> SignInScreen()
                    showOnboarding -> OnboardingScreen(
                        accountId = userId,
                        onComplete = { firstPlanChoice ->
                            showOnboarding = false
                            initialMission = firstPlanChoice
                        }
                    )
                    else -> ZiaNavHost(initialMission, onInitialMissionConsumed = { initialMission = null }, accountId = userId)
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
