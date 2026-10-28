package com.zia.app.data.api

import com.google.gson.Gson
import com.google.gson.JsonObject
import com.zia.app.domain.AppSession
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import okhttp3.Call
import okhttp3.Callback
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import java.io.IOException
import javax.inject.Inject
import javax.inject.Singleton

sealed class SseEvent {
    data class Context(val data: JsonObject) : SseEvent()
    data class Token(val text: String) : SseEvent()
    data class ToolCall(val data: JsonObject) : SseEvent()
    data class ToolResult(val data: JsonObject) : SseEvent()
    data class Final(val data: JsonObject) : SseEvent()
    data class Refusal(val reason: String) : SseEvent()
    data class QuotaExceeded(val message: String) : SseEvent()
    data class Done(val elapsedMs: Int) : SseEvent()
    data class Error(val message: String) : SseEvent()
    data object Unauthorized : SseEvent()
}

@Singleton
class SseClient @Inject constructor(
    private val okHttpClient: OkHttpClient,
    private val appSession: AppSession,
    private val gson: Gson
) {
    private var currentCall: Call? = null

    fun postStream(path: String, body: Any): Flow<SseEvent> = callbackFlow {
        val json = gson.toJson(body)
        val requestBody = json.toRequestBody("application/json".toMediaType())

        val requestBuilder = Request.Builder()
            .url("${BASE_URL}${path.removePrefix("/")}")
            .post(requestBody)
            .addHeader("Accept", "text/event-stream")
            .addHeader("X-Platform", "android")
            .addHeader("X-App-Version", "1.6.0")

        appSession.jwt?.let { requestBuilder.addHeader("Authorization", "Bearer $it") }

        val call = okHttpClient.newCall(requestBuilder.build())
        currentCall = call

        call.enqueue(object : Callback {
            override fun onResponse(call: Call, response: Response) {
                if (response.code == 401) {
                    trySend(SseEvent.Unauthorized)
                    appSession.signOut()
                    close()
                    return
                }
                if (!response.isSuccessful) {
                    trySend(SseEvent.Error("HTTP ${response.code}"))
                    close()
                    return
                }

                val source = response.body?.source()
                if (source == null) {
                    trySend(SseEvent.Error("Empty response"))
                    close()
                    return
                }

                val buffer = StringBuilder()
                try {
                    while (!source.exhausted()) {
                        val line = source.readUtf8Line() ?: break
                        buffer.append(line)
                        parseBuffer(buffer) { event -> trySend(event) }
                    }
                } catch (e: IOException) {
                    if (!call.isCanceled()) {
                        trySend(SseEvent.Error(e.message ?: "Connection error"))
                    }
                } finally {
                    close()
                }
            }

            override fun onFailure(call: Call, e: IOException) {
                if (!call.isCanceled()) {
                    trySend(SseEvent.Error(e.message ?: "Network error"))
                }
                close()
            }
        })

        awaitClose { call.cancel() }
    }

    fun cancel() {
        currentCall?.cancel()
    }

    private fun parseBuffer(buffer: StringBuilder, emit: (SseEvent) -> Unit) {
        var startIndex = 0

        while (startIndex < buffer.length) {
            while (startIndex < buffer.length && buffer[startIndex].isWhitespace()) {
                startIndex++
            }
            if (startIndex >= buffer.length || buffer[startIndex] != '{') break

            var depth = 0
            var currentIndex = startIndex
            var foundEnd = false

            while (currentIndex < buffer.length) {
                when (buffer[currentIndex]) {
                    '{' -> depth++
                    '}' -> {
                        depth--
                        if (depth == 0) {
                            foundEnd = true
                            currentIndex++
                            break
                        }
                    }
                }
                currentIndex++
            }

            if (!foundEnd) break

            val jsonString = buffer.substring(startIndex, currentIndex)
            try {
                val obj = gson.fromJson(jsonString, JsonObject::class.java)
                val event = obj.get("event")?.asString ?: continue
                handleEvent(event, obj, emit)
            } catch (_: Exception) { }

            startIndex = currentIndex
        }

        if (startIndex > 0) {
            buffer.delete(0, startIndex)
        }
    }

    private fun handleEvent(event: String, obj: JsonObject, emit: (SseEvent) -> Unit) {
        when (event) {
            "context" -> emit(SseEvent.Context(obj.getAsJsonObject("data") ?: JsonObject()))
            "token" -> emit(SseEvent.Token(obj.get("data")?.asString ?: ""))
            "tool_call" -> emit(SseEvent.ToolCall(obj.getAsJsonObject("data") ?: JsonObject()))
            "tool_result" -> emit(SseEvent.ToolResult(obj.getAsJsonObject("data") ?: JsonObject()))
            "final" -> emit(SseEvent.Final(obj.getAsJsonObject("data") ?: JsonObject()))
            "refusal" -> emit(SseEvent.Refusal(obj.get("data")?.asString ?: ""))
            "quota_exceeded" -> {
                val msg = obj.getAsJsonObject("data")?.get("message")?.asString ?: "Monthly quota exceeded"
                emit(SseEvent.QuotaExceeded(msg))
            }
            "done" -> {
                val ms = obj.get("elapsed_ms")?.asInt ?: 0
                emit(SseEvent.Done(ms))
            }
            "error" -> emit(SseEvent.Error(obj.get("data")?.asString ?: "Unknown error"))
        }
    }

    companion object {
        const val BASE_URL = "https://parenting-assistant-api.vercel.app/"
    }
}
