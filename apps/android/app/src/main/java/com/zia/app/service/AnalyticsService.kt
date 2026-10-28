package com.zia.app.service

import android.content.Context
import dagger.hilt.android.qualifiers.ApplicationContext
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class AnalyticsService @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private var isInitialized = false

    fun initialize(posthogApiKey: String? = null, sentryDsn: String? = null) {
        if (isInitialized) return
        // PostHog init — uncomment when API key is configured:
        // posthogApiKey?.let {
        //     val config = PostHogAndroidConfig(it).apply {
        //         host = "https://us.i.posthog.com"
        //     }
        //     PostHogAndroid.setup(context, config)
        // }
        //
        // Sentry init — uncomment when DSN is configured:
        // sentryDsn?.let {
        //     SentryAndroid.init(context) { options ->
        //         options.dsn = it
        //         options.tracesSampleRate = 0.2
        //         options.isEnableAutoSessionTracking = true
        //     }
        // }
        isInitialized = true
    }

    fun identify(userId: Int) {
        // PostHogAndroid.with(context)?.identify(userId.toString())
    }

    fun capture(event: String, properties: Map<String, Any>? = null) {
        // PostHogAndroid.with(context)?.capture(event, properties)
    }

    fun screen(name: String) {
        // PostHogAndroid.with(context)?.screen(name)
    }

    fun captureError(throwable: Throwable, context: Map<String, String>? = null) {
        // Sentry.captureException(throwable)
    }

    fun addBreadcrumb(category: String, message: String) {
        // Sentry.addBreadcrumb(Breadcrumb().apply {
        //     this.category = category
        //     this.message = message
        // })
    }
}
