package com.zia.app.domain

import com.zia.app.data.repository.AuthRepository
import kotlinx.coroutines.*
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class TokenRefreshManager @Inject constructor(
    private val authRepository: AuthRepository,
    private val appSession: AppSession
) {
    private var job: Job? = null
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())

    fun start() {
        stop()
        job = scope.launch {
            while (isActive) {
                delay(REFRESH_INTERVAL_MS)
                if (appSession.jwt != null) {
                    authRepository.refreshToken()
                }
            }
        }
    }

    fun stop() {
        job?.cancel()
        job = null
    }

    companion object {
        private const val REFRESH_INTERVAL_MS = 15 * 60 * 1000L // 15 minutes
    }
}
