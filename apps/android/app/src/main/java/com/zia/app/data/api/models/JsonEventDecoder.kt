package com.zia.app.data.api.models

import com.google.gson.JsonObject
import com.google.gson.JsonParser

/** The backend sends concatenated JSON objects; braces inside quoted text are data. */
class JsonEventDecoder {
    private val buffer = StringBuilder()

    fun append(text: String): List<JsonObject> {
        buffer.append(text)
        val events = mutableListOf<JsonObject>()
        var start = 0
        var index = 0
        var depth = 0
        var quoted = false
        var escaped = false
        while (index < buffer.length) {
            val char = buffer[index]
            if (depth == 0 && char.isWhitespace()) {
                start = ++index
                continue
            }
            if (depth == 0) require(char == '{') { "Unexpected response frame" }
            if (quoted) {
                when {
                    escaped -> escaped = false
                    char == '\\' -> escaped = true
                    char == '"' -> quoted = false
                }
            } else {
                when (char) {
                    '"' -> quoted = true
                    '{' -> depth++
                    '}' -> depth--
                }
            }
            index++
            if (depth == 0) {
                events.add(JsonParser.parseString(buffer.substring(start, index)).asJsonObject)
                start = index
            }
        }
        if (start > 0) buffer.delete(0, start)
        return events
    }

    fun finish() { require(buffer.toString().isBlank()) { "Incomplete response frame" } }
}
