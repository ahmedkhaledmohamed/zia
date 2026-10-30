package com.zia.app.ui.meals

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.contentDescription
import androidx.core.content.ContextCompat
import com.zia.app.ui.theme.DS

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DinnerReminderSettings(viewModel: MealWeekViewModel, timezone: String) {
    val state by viewModel.dinnerReminders.collectAsState()
    val context = LocalContext.current
    var denied by remember { mutableStateOf(false) }
    var chooseTime by remember { mutableStateOf(false) }
    var requestingPermission by remember { mutableStateOf(false) }
    val permission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { allowed ->
        denied = !allowed
        requestingPermission = false
        viewModel.configureDinnerReminders(allowed, state.hour, state.minute)
    }
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(DS.Spacing.md), verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Assigned dinner reminders", Modifier.weight(1f), style = DS.Typography.labelLarge)
                Switch(checked = state.enabled, enabled = !requestingPermission,
                    modifier = Modifier.semantics { contentDescription = "Assigned dinner reminders" },
                    onCheckedChange = { enabled ->
                    denied = false
                    if (enabled && Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context,
                        Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                        requestingPermission = true
                        permission.launch(Manifest.permission.POST_NOTIFICATIONS)
                    } else viewModel.configureDinnerReminders(enabled, state.hour, state.minute)
                })
            }
            Text("On this device, for saved dinner dates only. No assigned dinner means no reminder. Times use ${state.timezone ?: timezone}; Android may deliver later.", style = DS.Typography.caption)
            TextButton(onClick = { chooseTime = true }) { Text("Around %02d:%02d".format(state.hour, state.minute)) }
            if (state.enabled && state.problem == null) Text("${state.count} upcoming dinner reminders", style = DS.Typography.caption)
            val problem = state.problem ?: if (denied) "Notifications weren't allowed. You can enable them in Android settings." else null
            if (problem != null) {
                Text(problem, style = DS.Typography.caption)
                TextButton(onClick = { context.startActivity(Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                    .putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)) }) { Text("Notification settings") }
            }
        }
    }
    if (chooseTime) {
        val picker = rememberTimePickerState(initialHour = state.hour, initialMinute = state.minute, is24Hour = true)
        AlertDialog(onDismissRequest = { chooseTime = false }, title = { Text("Dinner reminder time") },
            text = { TimePicker(picker) }, confirmButton = {
                TextButton(onClick = {
                    viewModel.configureDinnerReminders(state.enabled, picker.hour, picker.minute)
                    chooseTime = false
                }) { Text("Save time") }
            }, dismissButton = { TextButton(onClick = { chooseTime = false }) { Text("Cancel") } })
    }
}
