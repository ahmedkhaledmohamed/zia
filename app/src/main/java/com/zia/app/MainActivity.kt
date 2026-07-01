package com.zia.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import com.zia.app.domain.AppSession
import com.zia.app.ui.auth.SignInScreen
import com.zia.app.ui.navigation.ZiaNavHost
import com.zia.app.ui.theme.ZiaTheme
import dagger.hilt.android.AndroidEntryPoint
import javax.inject.Inject

@AndroidEntryPoint
class MainActivity : ComponentActivity() {

    @Inject
    lateinit var appSession: AppSession

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        setContent {
            ZiaTheme {
                val isAuthenticated by appSession.isAuthenticated.collectAsState()

                if (isAuthenticated) {
                    ZiaNavHost()
                } else {
                    SignInScreen()
                }
            }
        }
    }
}
