package com.zia.app.ui.auth

import android.app.Activity
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.credentials.CredentialManager
import androidx.credentials.GetCredentialRequest
import androidx.credentials.exceptions.NoCredentialException
import androidx.hilt.navigation.compose.hiltViewModel
import com.google.android.libraries.identity.googleid.GetSignInWithGoogleOption
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential
import com.zia.app.ui.theme.DS
import kotlinx.coroutines.launch

@Composable
fun SignInScreen(viewModel: AuthViewModel = hiltViewModel()) {
    val uiState by viewModel.uiState.collectAsState()
    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    Box(
        modifier = Modifier.fillMaxSize(),
        contentAlignment = Alignment.Center
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            modifier = Modifier.padding(horizontal = 32.dp)
        ) {
            Text(
                text = "Zia",
                style = DS.Typography.displayLarge,
                color = DS.Colors.textPrimary
            )
            Spacer(modifier = Modifier.height(8.dp))
            Text(
                text = "AI Plans Your Family's Week in Seconds",
                style = DS.Typography.body,
                color = DS.Colors.textSecondary,
                textAlign = TextAlign.Center
            )
            Spacer(modifier = Modifier.height(48.dp))

            if (uiState.isLoading) {
                CircularProgressIndicator()
            } else {
                Button(
                    onClick = {
                        viewModel.clearError()
                        scope.launch {
                            try {
                                val credentialManager = CredentialManager.create(context)
                                val googleIdOption = GetSignInWithGoogleOption.Builder(GOOGLE_WEB_CLIENT_ID)
                                    .build()

                                val request = GetCredentialRequest.Builder()
                                    .addCredentialOption(googleIdOption)
                                    .build()

                                val result = credentialManager.getCredential(
                                    request = request,
                                    context = context as Activity
                                )
                                val credential = result.credential
                                val googleIdToken = GoogleIdTokenCredential
                                    .createFrom(credential.data)
                                    .idToken

                                viewModel.onGoogleIdToken(googleIdToken)
                            } catch (e: androidx.credentials.exceptions.GetCredentialCancellationException) {
                                // User cancelled — do nothing
                            } catch (e: NoCredentialException) {
                                viewModel.onSignInError(
                                    "Google sign-in is unavailable. Sign in to your Google account in Android Settings, then try again."
                                )
                            } catch (e: Exception) {
                                viewModel.onSignInError(
                                    "Couldn't connect to Google. Check your connection and try again."
                                )
                            }
                        }
                    },
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(52.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = DS.Colors.primaryButton
                    ),
                    shape = MaterialTheme.shapes.medium
                ) {
                    Text("Continue with Google", style = DS.Typography.labelLarge)
                }
            }

            uiState.error?.let { error ->
                Spacer(modifier = Modifier.height(16.dp))
                Text(
                    text = error,
                    color = DS.Colors.danger,
                    style = DS.Typography.caption
                )
            }
        }
    }
}

private const val GOOGLE_WEB_CLIENT_ID = "946865924755-j44nfrm7n0rg5f6jpkst1efkjf8dqh3t.apps.googleusercontent.com"
