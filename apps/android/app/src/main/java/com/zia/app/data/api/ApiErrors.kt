package com.zia.app.data.api

import com.google.gson.JsonParser
import retrofit2.HttpException

fun Throwable.userMessage(fallback: String): String {
    if (this !is HttpException || code() !in listOf(400, 409, 429)) return fallback
    return runCatching {
        JsonParser.parseString(response()?.errorBody()?.string()).asJsonObject.get("detail")
            ?.takeIf { it.isJsonPrimitive && it.asJsonPrimitive.isString }?.asString
            ?.takeIf { it.isNotBlank() && it.length <= 400 }
    }.getOrNull() ?: fallback
}
