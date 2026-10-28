package com.zia.app.ui.meals

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.zia.app.data.repository.GroceryRepository
import com.zia.app.ui.components.DSButton
import com.zia.app.ui.components.DSButtonStyle
import com.zia.app.ui.theme.DS
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class GroceryItem(
    val name: String,
    val aisle: String = "Other",
    val quantity: String? = null,
    val isChecked: Boolean = false
)

data class GroceryChecklistState(
    val sessionId: Int? = null,
    val items: List<GroceryItem> = emptyList(),
    val isLoading: Boolean = true,
    val showCompleteConfirm: Boolean = false,
    val error: String? = null
) {
    val checkedCount get() = items.count { it.isChecked }
    val totalCount get() = items.size
    val progress get() = if (totalCount > 0) checkedCount.toFloat() / totalCount else 0f
    val aisles get() = items.map { it.aisle }.distinct().sorted()
}

@HiltViewModel
class GroceryChecklistViewModel @Inject constructor(
    private val groceryRepository: GroceryRepository
) : ViewModel() {

    private val _state = MutableStateFlow(GroceryChecklistState())
    val state: StateFlow<GroceryChecklistState> = _state.asStateFlow()

    fun loadActiveSession() {
        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true)
            groceryRepository.getActiveSession().onSuccess { response ->
                if (response.hasActiveSession && response.session != null) {
                    val session = response.session
                    _state.value = _state.value.copy(
                        sessionId = session.id,
                        isLoading = false
                    )
                } else {
                    _state.value = _state.value.copy(isLoading = false)
                }
            }.onFailure {
                _state.value = _state.value.copy(isLoading = false, error = it.message)
            }
        }
    }

    fun toggleItem(itemName: String) {
        val sessionId = _state.value.sessionId ?: return
        val items = _state.value.items.toMutableList()
        val index = items.indexOfFirst { it.name == itemName }
        if (index >= 0) {
            val item = items[index]
            items[index] = item.copy(isChecked = !item.isChecked)
            _state.value = _state.value.copy(items = items)

            viewModelScope.launch {
                groceryRepository.checkItem(sessionId, itemName, items[index].isChecked)
            }
        }
    }

    fun completeSession() {
        val sessionId = _state.value.sessionId ?: return
        viewModelScope.launch {
            groceryRepository.completeSession(sessionId)
        }
    }

    fun abandonSession() {
        val sessionId = _state.value.sessionId ?: return
        viewModelScope.launch {
            groceryRepository.abandonSession(sessionId)
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun GroceryChecklistScreen(
    onBack: () -> Unit = {},
    viewModel: GroceryChecklistViewModel = hiltViewModel()
) {
    val state by viewModel.state.collectAsState()

    LaunchedEffect(Unit) { viewModel.loadActiveSession() }

    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text("Grocery List", style = DS.Typography.subtitle) },
            navigationIcon = {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                }
            }
        )

        // Progress
        if (state.items.isNotEmpty()) {
            Column(modifier = Modifier.padding(horizontal = DS.Spacing.lg)) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Text("${state.checkedCount}/${state.totalCount} items", style = DS.Typography.labelMedium)
                    Text("${(state.progress * 100).toInt()}%", style = DS.Typography.labelMedium, color = DS.Colors.featureMeals)
                }
                Spacer(modifier = Modifier.height(DS.Spacing.xs))
                LinearProgressIndicator(
                    progress = { state.progress },
                    modifier = Modifier.fillMaxWidth(),
                    color = DS.Colors.featureMeals
                )
            }
        }

        if (state.isLoading) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
        } else {
            LazyColumn(
                modifier = Modifier.weight(1f),
                contentPadding = PaddingValues(DS.Spacing.lg),
                verticalArrangement = Arrangement.spacedBy(DS.Spacing.xs)
            ) {
                state.aisles.forEach { aisle ->
                    item {
                        Text(
                            text = aisle,
                            style = DS.Typography.labelLarge,
                            color = DS.Colors.textSecondary,
                            modifier = Modifier.padding(vertical = DS.Spacing.sm)
                        )
                    }
                    items(state.items.filter { it.aisle == aisle }, key = { it.name }) { item ->
                        GroceryItemRow(item = item, onToggle = { viewModel.toggleItem(item.name) })
                    }
                }
            }

            // Bottom actions
            if (state.items.isNotEmpty()) {
                Surface(shadowElevation = 8.dp) {
                    Row(
                        modifier = Modifier.padding(DS.Spacing.lg),
                        horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
                    ) {
                        DSButton(
                            text = "Abandon",
                            onClick = { viewModel.abandonSession(); onBack() },
                            style = DSButtonStyle.Ghost,
                            modifier = Modifier.weight(1f)
                        )
                        DSButton(
                            text = "Done Shopping",
                            onClick = { viewModel.completeSession(); onBack() },
                            modifier = Modifier.weight(1f)
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun GroceryItemRow(item: GroceryItem, onToggle: () -> Unit) {
    Card(
        onClick = onToggle,
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(DS.Radius.sm),
        colors = CardDefaults.cardColors(
            containerColor = if (item.isChecked) DS.Colors.featureMealsSoft.copy(alpha = 0.5f) else DS.Colors.cardBackground
        )
    ) {
        Row(
            modifier = Modifier.padding(horizontal = DS.Spacing.lg, vertical = DS.Spacing.md),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
        ) {
            Checkbox(checked = item.isChecked, onCheckedChange = { onToggle() })
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = item.name,
                    style = DS.Typography.body,
                    textDecoration = if (item.isChecked) TextDecoration.LineThrough else null,
                    color = if (item.isChecked) DS.Colors.textTertiary else DS.Colors.textPrimary
                )
                item.quantity?.let {
                    Text(it, style = DS.Typography.caption, color = DS.Colors.textTertiary)
                }
            }
        }
    }
}
