package com.zia.app.domain

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import javax.inject.Inject
import javax.inject.Singleton
import com.zia.widgets.DinnerWidgetStore
import com.zia.app.service.DinnerReminderScheduler

@Singleton
class AppSession @Inject constructor(
    @ApplicationContext private val context: Context,
    private val dinnerReminders: DinnerReminderScheduler
) {
    private val masterKey = MasterKey.Builder(context)
        .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
        .build()

    private val prefs: SharedPreferences = EncryptedSharedPreferences.create(
        context,
        "zia_secure_prefs",
        masterKey,
        EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
        EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
    )

    private val _isAuthenticated = MutableStateFlow(prefs.getString(KEY_JWT, null) != null)
    val isAuthenticated: StateFlow<Boolean> = _isAuthenticated.asStateFlow()

    private val _userId = MutableStateFlow(prefs.getInt(KEY_USER_ID, -1).takeIf { it != -1 })
    val userId: StateFlow<Int?> = _userId.asStateFlow()

    init {
        DinnerWidgetStore.bind(context, _userId.value.takeIf { _isAuthenticated.value })
        dinnerReminders.refresh()
    }

    val jwt: String? get() = prefs.getString(KEY_JWT, null)

    fun signIn(userId: Int, jwt: String) {
        DinnerWidgetStore.bind(context, userId)
        dinnerReminders.refresh()
        prefs.edit()
            .putInt(KEY_USER_ID, userId)
            .putString(KEY_JWT, jwt)
            .apply()
        _userId.value = userId
        _isAuthenticated.value = true
    }

    fun updateJwt(jwt: String) {
        prefs.edit().putString(KEY_JWT, jwt).apply()
    }

    fun signOut() {
        DinnerWidgetStore.bind(context, null)
        dinnerReminders.refresh()
        prefs.edit().clear().apply()
        _userId.value = null
        _isAuthenticated.value = false
    }

    var hasCompletedOnboarding: Boolean
        get() = prefs.getBoolean(KEY_ONBOARDING, false)
        set(value) { prefs.edit().putBoolean(KEY_ONBOARDING, value).apply() }

    companion object {
        private const val KEY_JWT = "jwt"
        private const val KEY_USER_ID = "user_id"
        private const val KEY_ONBOARDING = "onboarding_completed"
    }
}
