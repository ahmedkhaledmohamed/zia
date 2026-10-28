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
            appSession.jwt?.let { addHeader("Authorization", "Bearer $it") }
            addHeader("X-Platform", "android")
            addHeader("X-App-Version", "1.6.0")
        }.build()

        val response = chain.proceed(request)

        if (response.code == 401) {
            appSession.signOut()
        }

        return response
    }
}
