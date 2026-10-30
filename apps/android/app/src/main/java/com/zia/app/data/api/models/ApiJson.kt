package com.zia.app.data.api.models

import com.google.gson.Gson
import com.google.gson.GsonBuilder

// Null amounts must reach the server as unknown, never fall back to a default of one.
fun apiGson(): Gson = GsonBuilder().serializeNulls().create()
