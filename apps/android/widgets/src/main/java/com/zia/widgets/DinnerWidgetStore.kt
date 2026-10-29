package com.zia.widgets

import android.content.Context
import android.content.SharedPreferences
import androidx.glance.appwidget.updateAll
import com.zia.widgets.model.DatedDinnerCalendar
import com.zia.widgets.model.DatedDinnerEntry
import java.util.UUID
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.distinctUntilChanged
import org.json.JSONArray
import org.json.JSONObject

object DinnerWidgetStore {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private fun prefs(context: Context) = context.getSharedPreferences("zia_widget_data", Context.MODE_PRIVATE)

    data class Account(val owner: Int, val generation: String)

    @Synchronized
    fun bind(context: Context, owner: Int?) {
        val prefs = prefs(context)
        if (owner != null && prefs.getInt("dinner_owner", -1) == owner && prefs.contains("dinner_generation")) return
        prefs.edit().remove("dated_dinner_calendar_v1").remove("widget_dinner_title")
            .remove("widget_dinner_description").putInt("dinner_owner", owner ?: -1)
            .putString("dinner_generation", UUID.randomUUID().toString()).apply()
        update(context)
    }

    @Synchronized
    fun account(context: Context): Account? {
        val prefs = prefs(context)
        val owner = prefs.getInt("dinner_owner", -1).takeIf { it > 0 } ?: return null
        return Account(owner, prefs.getString("dinner_generation", null) ?: return null)
    }

    @Synchronized
    fun store(context: Context, account: Account, value: DatedDinnerCalendar): Boolean {
        if (account(context) != account || value.ownerId != account.owner) return false
        val entries = JSONArray()
        value.entries.forEach { entries.put(JSONObject().put("date", it.date).put("title", it.title)
            .put("servings", it.servings).put("artifactId", it.artifactId)) }
        val json = JSONObject().put("ownerId", value.ownerId).put("timezone", value.timezone).put("entries", entries)
        prefs(context).edit().putString("dated_dinner_calendar_v1", json.toString()).apply()
        update(context)
        return true
    }

    @Synchronized
    fun read(context: Context): Pair<Account, DatedDinnerCalendar>? = runCatching {
        val account = account(context) ?: return null
        val json = JSONObject(prefs(context).getString("dated_dinner_calendar_v1", null) ?: return null)
        if (json.getInt("ownerId") != account.owner) return null
        val list = json.getJSONArray("entries")
        val entries = (0 until list.length()).map { index -> list.getJSONObject(index).let {
            DatedDinnerEntry(it.getString("date"), it.getString("title"), it.getInt("servings"), it.getInt("artifactId"))
        } }
        account to DatedDinnerCalendar(account.owner, json.getString("timezone"), entries)
    }.getOrNull()

    // Glance updates do not restart an active provideGlance session. Observe its data in composition.
    fun observe(context: Context) = callbackFlow {
        val prefs = prefs(context)
        val listener = SharedPreferences.OnSharedPreferenceChangeListener { _, key ->
            if (key == null || key in setOf("dinner_owner", "dinner_generation", "dated_dinner_calendar_v1")) {
                trySend(read(context))
            }
        }
        prefs.registerOnSharedPreferenceChangeListener(listener)
        trySend(read(context))
        awaitClose { prefs.unregisterOnSharedPreferenceChangeListener(listener) }
    }.distinctUntilChanged()

    private fun update(context: Context) {
        val application = context.applicationContext
        scope.launch { runCatching { TodaysDinnerWidget().updateAll(application) } }
    }
}
