package com.zia.app.data.api

import com.zia.app.domain.AppSession
import okhttp3.Interceptor
import okhttp3.Response
import javax.inject.Inject

class AuthInterceptor @Inject constructor(
    private val appSession: AppSession
) : Interceptor {

    override fun intercept(chain: Interceptor.Chain): Response {
        val original = chain.request()

        val request = original.newBuilder().apply {
            if (original.header("Authorization") == null) appSession.jwt?.let { header("Authorization", "Bearer $it") }
            addHeader("X-Platform", "android")
            addHeader("X-App-Version", "1.6.0")
        }.build()

        val response = chain.proceed(request)

        if (response.code == 401 && request.header("Authorization") == appSession.jwt?.let { "Bearer $it" }) {
            appSession.signOut()
        }

        return response
    }
}
