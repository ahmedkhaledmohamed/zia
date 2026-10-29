package com.zia.app.ui.meals

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.zia.app.data.api.models.GrocerySessionItem
import com.zia.app.data.api.models.GrocerySessionResponse
import com.zia.app.data.api.models.quantityLabel
import com.zia.app.data.api.userMessage
import com.zia.app.data.repository.GroceryRepository
import com.zia.app.ui.components.DSButton
import com.zia.app.ui.components.DSButtonStyle
import com.zia.app.ui.theme.DS
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class GroceryChecklistState(
    val sessionId: Int? = null,
    val status: String? = null,
    val items: List<GrocerySessionItem> = emptyList(),
    val autoAddToPantry: Boolean = false,
    val pantryAddedCount: Int? = null,
    val isLoading: Boolean = true,
    val isUpdating: Boolean = false,
    val showCompleteConfirm: Boolean = false,
    val showAbandonConfirm: Boolean = false,
    val conflictingSessionId: Int? = null,
    val error: String? = null
) {
    val checkedCount get() = items.count { it.checked }
    val totalCount get() = items.size
    val progress get() = if (totalCount > 0) checkedCount.toFloat() / totalCount else 0f
    val aisles get() = items.map { it.aisle?.takeIf(String::isNotBlank) ?: "Other" }.distinct().sorted()
    val finished get() = status == "completed" || status == "abandoned"
}

@HiltViewModel
class GroceryChecklistViewModel @Inject constructor(
    private val groceryRepository: GroceryRepository,
    private val savedStateHandle: SavedStateHandle
) : ViewModel() {
    private val _state = MutableStateFlow(GroceryChecklistState())
    val state: StateFlow<GroceryChecklistState> = _state.asStateFlow()
    private var retryAction: (() -> Unit)? = null

    init { load() }

    private fun showSession(session: GrocerySessionResponse) {
        check(session.id > 0 && session.status in listOf("in_progress", "completed", "abandoned") && session.items != null)
        savedStateHandle["sessionId"] = session.id
        _state.value = _state.value.copy(sessionId = session.id, status = session.status,
            items = session.items, autoAddToPantry = session.autoAddToPantry,
            isLoading = false, isUpdating = false, error = null, conflictingSessionId = null)
    }

    fun load() {
        if (_state.value.isUpdating) return
        _state.value = _state.value.copy(isLoading = true, error = null, conflictingSessionId = null)
        viewModelScope.launch {
            try {
                val sessionId = savedStateHandle.get<Int>("sessionId")
                val artifactId = savedStateHandle.get<Int>("artifactId")?.takeIf { it > 0 }
                val session = when {
                    sessionId != null -> groceryRepository.getSession(sessionId).getOrThrow()
                    artifactId != null -> groceryRepository.startSession(artifactId,
                        savedStateHandle.get<Boolean>("usePantry") ?: true).getOrThrow()
                    else -> {
                        val active = groceryRepository.getActiveSession().getOrThrow()
                        if (!active.hasActiveSession) {
                            _state.value = GroceryChecklistState(isLoading = false)
                            return@launch
                        }
                        requireNotNull(active.session)
                    }
                }
                if (session.error == "active_session_exists") {
                    _state.value = _state.value.copy(isLoading = false,
                        conflictingSessionId = session.activeSession?.id,
                        error = "Another shopping trip is already open. Resume it before starting this plan's list.")
                } else showSession(session)
                retryAction = null
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                _state.value = _state.value.copy(isLoading = false,
                    error = e.userMessage("Couldn't load the shopping list. Try again."))
                retryAction = ::load
            }
        }
    }

    fun resumeExistingTrip() {
        val id = _state.value.conflictingSessionId?.takeIf { it > 0 } ?: return
        savedStateHandle["sessionId"] = id
        load()
    }

    fun retry() { retryAction?.invoke() }

    fun toggleItem(item: GrocerySessionItem) {
        val s = _state.value
        val id = s.sessionId ?: return
        if (s.isUpdating || s.finished || s.isLoading) return
        val checked = !item.checked
        _state.value = s.copy(isUpdating = true, error = null)
        viewModelScope.launch {
            try {
                val response = groceryRepository.checkItem(id, item.name, item.unit.orEmpty(), checked).getOrThrow()
                check(response.sessionId == id)
                _state.value = _state.value.copy(isUpdating = false,
                    items = _state.value.items.map {
                        if (it.name == item.name && it.unit.orEmpty() == item.unit.orEmpty()) it.copy(checked = checked, skipped = false) else it
                    })
                retryAction = null
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                _state.value = _state.value.copy(isUpdating = false,
                    error = e.userMessage("This item wasn't confirmed. Try again."))
                retryAction = { toggleItem(item) }
            }
        }
    }

    fun showComplete(show: Boolean) { _state.value = _state.value.copy(showCompleteConfirm = show) }
    fun showAbandon(show: Boolean) { _state.value = _state.value.copy(showAbandonConfirm = show) }

    fun completeSession() {
        val s = _state.value
        val id = s.sessionId ?: return
        if (s.isUpdating || s.finished) return
        _state.value = s.copy(isUpdating = true, showCompleteConfirm = false, error = null)
        viewModelScope.launch {
            try {
                // A lost completion response must not add pantry stock a second time on retry.
                val current = groceryRepository.getSession(id).getOrThrow()
                if (current.status == "completed" || current.status == "abandoned") {
                    showSession(current)
                } else {
                    val response = groceryRepository.completeSession(id).getOrThrow()
                    check(response.sessionId == id && response.status == "completed")
                    _state.value = _state.value.copy(isUpdating = false, status = "completed",
                        pantryAddedCount = response.itemsAddedToPantry?.size)
                }
                retryAction = null
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                _state.value = _state.value.copy(isUpdating = false,
                    error = e.userMessage("Shopping wasn't confirmed as complete. Your list is still here. Try again."))
                retryAction = ::completeSession
            }
        }
    }

    fun abandonSession() {
        val s = _state.value
        val id = s.sessionId ?: return
        if (s.isUpdating || s.finished) return
        _state.value = s.copy(isUpdating = true, showAbandonConfirm = false, error = null)
        viewModelScope.launch {
            try {
                val current = groceryRepository.getSession(id).getOrThrow()
                if (current.status == "completed" || current.status == "abandoned") showSession(current)
                else {
                    groceryRepository.abandonSession(id).getOrThrow()
                    _state.value = _state.value.copy(isUpdating = false, status = "abandoned")
                }
                retryAction = null
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                _state.value = _state.value.copy(isUpdating = false,
                    error = e.userMessage("Couldn't end this trip. Your list is still here. Try again."))
                retryAction = ::abandonSession
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun GroceryChecklistScreen(onBack: () -> Unit = {}, viewModel: GroceryChecklistViewModel = hiltViewModel()) {
    val state by viewModel.state.collectAsState()
    BackHandler(enabled = state.isUpdating) { /* Wait for confirmation before leaving. */ }
    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(title = { Text("Shopping list", style = DS.Typography.subtitle) }, navigationIcon = {
            IconButton(onClick = onBack, enabled = !state.isUpdating) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back") }
        })
        state.error?.let { error ->
            Column(Modifier.fillMaxWidth().padding(DS.Spacing.lg)) {
                Text(error, color = DS.Colors.danger)
                if (state.conflictingSessionId != null) {
                    TextButton(onClick = viewModel::resumeExistingTrip) { Text("Resume existing trip") }
                } else TextButton(onClick = viewModel::retry, enabled = !state.isUpdating) { Text("Retry") }
            }
        }
        when {
            state.isLoading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
            state.finished -> Column(Modifier.fillMaxSize().padding(DS.Spacing.lg), verticalArrangement = Arrangement.Center) {
                Text(if (state.status == "completed") "Shopping complete" else "Trip ended", style = DS.Typography.title)
                Spacer(Modifier.height(DS.Spacing.md))
                if (state.status == "completed") {
                    Text("${state.checkedCount} of ${state.totalCount} items checked.")
                    state.pantryAddedCount?.let { Text("$it measured items added to pantry. Unknown quantities weren't added.") }
                } else Text("This trip didn't add items to your pantry.")
                Spacer(Modifier.height(DS.Spacing.lg))
                DSButton(text = "Back to plan", onClick = onBack)
            }
            state.sessionId == null && state.error == null -> Column(Modifier.fillMaxSize().padding(DS.Spacing.lg), verticalArrangement = Arrangement.Center) {
                Text("No shopping trip in progress", style = DS.Typography.subtitle)
                Text("Open a saved meal plan to start its shopping list.")
                Spacer(Modifier.height(DS.Spacing.lg))
                DSButton(text = "Back to plans", onClick = onBack)
            }
            state.sessionId != null -> {
                Column(Modifier.padding(horizontal = DS.Spacing.lg)) {
                    Text("${state.checkedCount} of ${state.totalCount} items", style = DS.Typography.labelLarge)
                    LinearProgressIndicator(progress = { state.progress }, modifier = Modifier.fillMaxWidth().padding(vertical = DS.Spacing.sm))
                    if (state.isUpdating) Text("Saving…", style = DS.Typography.caption)
                    if (state.items.isEmpty()) Text("Everything is covered by the pantry quantities used for this trip.")
                }
                LazyColumn(Modifier.weight(1f), contentPadding = PaddingValues(DS.Spacing.lg), verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                    state.aisles.forEach { aisle ->
                        item { Text(aisle.replaceFirstChar { it.uppercase() }, style = DS.Typography.labelLarge) }
                        items(state.items.filter { (it.aisle?.takeIf(String::isNotBlank) ?: "Other") == aisle },
                            key = { "${it.name.length}:${it.name}:${it.unit.orEmpty()}" }) { item ->
                            GroceryItemRow(item, !state.isUpdating) { viewModel.toggleItem(item) }
                        }
                    }
                }
                Surface(shadowElevation = 4.dp) {
                    Column(Modifier.padding(DS.Spacing.lg), verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                        DSButton(text = "Finish shopping", onClick = { viewModel.showComplete(true) }, enabled = !state.isUpdating)
                        DSButton(text = "End trip without pantry update", onClick = { viewModel.showAbandon(true) },
                            style = DSButtonStyle.Ghost, enabled = !state.isUpdating)
                    }
                }
            }
        }
    }
    if (state.showCompleteConfirm) AlertDialog(
        onDismissRequest = { viewModel.showComplete(false) }, title = { Text("Finish shopping?") },
        text = { Text(if (state.autoAddToPantry)
            "${state.checkedCount} of ${state.totalCount} items are checked. Checked items with measured quantities will be added to your pantry."
            else "${state.checkedCount} of ${state.totalCount} items are checked. This will finish your shopping trip.") },
        confirmButton = { TextButton(onClick = viewModel::completeSession) { Text("Finish shopping") } },
        dismissButton = { TextButton(onClick = { viewModel.showComplete(false) }) { Text("Keep shopping") } }
    )
    if (state.showAbandonConfirm) AlertDialog(
        onDismissRequest = { viewModel.showAbandon(false) }, title = { Text("End this trip?") },
        text = { Text("Your checked items won't be added to pantry. The meal plan stays saved.") },
        confirmButton = { TextButton(onClick = viewModel::abandonSession) { Text("End trip") } },
        dismissButton = { TextButton(onClick = { viewModel.showAbandon(false) }) { Text("Keep shopping") } }
    )
}

@Composable
private fun GroceryItemRow(item: GrocerySessionItem, enabled: Boolean, onToggle: () -> Unit) {
    Card(onClick = onToggle, enabled = enabled, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(DS.Radius.sm)) {
        Row(Modifier.padding(DS.Spacing.md), verticalAlignment = Alignment.CenterVertically) {
            Checkbox(checked = item.checked, onCheckedChange = { onToggle() }, enabled = enabled)
            Column(Modifier.weight(1f)) {
                Text(item.name, style = DS.Typography.body,
                    textDecoration = if (item.checked) TextDecoration.LineThrough else null)
                Text(quantityLabel(item.quantity, item.unit), style = DS.Typography.caption, color = DS.Colors.textSecondary)
            }
        }
    }
}
