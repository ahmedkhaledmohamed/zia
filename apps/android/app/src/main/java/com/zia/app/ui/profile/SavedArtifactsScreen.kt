package com.zia.app.ui.profile

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.zia.app.data.api.models.ArtifactResponse
import com.zia.app.data.repository.ArtifactRepository
import com.zia.app.ui.theme.DS
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.Job
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

@HiltViewModel
class SavedArtifactsViewModel @Inject constructor(
    private val artifactRepository: ArtifactRepository
) : ViewModel() {

    private val _artifacts = MutableStateFlow<List<ArtifactResponse>>(emptyList())
    val artifacts: StateFlow<List<ArtifactResponse>> = _artifacts.asStateFlow()

    private val _isLoading = MutableStateFlow(true)
    val isLoading: StateFlow<Boolean> = _isLoading.asStateFlow()

    private val _selectedFilter = MutableStateFlow<String?>(null)
    val selectedFilter: StateFlow<String?> = _selectedFilter.asStateFlow()

    private val _loadError = MutableStateFlow<String?>(null)
    val loadError: StateFlow<String?> = _loadError.asStateFlow()
    private var loadJob: Job? = null


    fun load() {
        loadJob?.cancel()
        loadJob = viewModelScope.launch {
            _isLoading.value = true
            _loadError.value = null
            val result = artifactRepository.getArtifacts(_selectedFilter.value)
            ensureActive()
            result.onSuccess {
                _artifacts.value = it
            }.onFailure {
                _loadError.value = "Couldn't load saved plans. Try again."
            }
            _isLoading.value = false
        }
    }

    fun setFilter(type: String?) {
        _selectedFilter.value = type
        load()
    }

    fun delete(id: Int) {
        viewModelScope.launch {
            artifactRepository.deleteArtifact(id).onSuccess {
                _artifacts.value = _artifacts.value.filter { it.id != id }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SavedArtifactsScreen(
    onBack: () -> Unit = {},
    onOpen: (Int) -> Unit = {},
    onCreateMealPlan: () -> Unit = {},
    onResumeShopping: () -> Unit = {},
    viewModel: SavedArtifactsViewModel = hiltViewModel()
) {
    LaunchedEffect(Unit) { viewModel.load() }
    val artifacts by viewModel.artifacts.collectAsState()
    val isLoading by viewModel.isLoading.collectAsState()
    val selectedFilter by viewModel.selectedFilter.collectAsState()
    val loadError by viewModel.loadError.collectAsState()

    val filters = listOf(null to "All", "meal_plan" to "Meals", "bedtime_routine" to "Routines", "chore_schedule" to "Chores")

    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text("Saved Plans", style = DS.Typography.subtitle) },
            navigationIcon = {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                }
            }
        )

        Row(Modifier.fillMaxWidth().padding(horizontal = DS.Spacing.lg), horizontalArrangement = Arrangement.SpaceBetween) {
            TextButton(onClick = onCreateMealPlan) { Text("New meal plan") }
            TextButton(onClick = onResumeShopping) { Text("Resume shopping") }
        }
        // Filter tabs
        ScrollableTabRow(
            selectedTabIndex = filters.indexOfFirst { it.first == selectedFilter }.coerceAtLeast(0),
            edgePadding = DS.Spacing.lg
        ) {
            filters.forEach { (type, label) ->
                Tab(
                    selected = selectedFilter == type,
                    onClick = { viewModel.setFilter(type) },
                    text = { Text(label) }
                )
            }
        }

        if (isLoading) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
        } else if (loadError != null) {
            Column(
                modifier = Modifier.fillMaxSize().padding(DS.Spacing.lg),
                verticalArrangement = Arrangement.Center,
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Text(loadError.orEmpty(), color = DS.Colors.danger)
                Spacer(Modifier.height(DS.Spacing.md))
                Button(onClick = viewModel::load) { Text("Retry") }
            }
        } else if (artifacts.isEmpty()) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text("📦", style = DS.Typography.displayLarge)
                    Spacer(modifier = Modifier.height(DS.Spacing.md))
                    Text("No saved plans yet", style = DS.Typography.subtitle, color = DS.Colors.textSecondary)
                    TextButton(onClick = onCreateMealPlan) { Text("Plan dinners") }
                }
            }
        } else {
            LazyColumn(
                contentPadding = PaddingValues(DS.Spacing.lg),
                verticalArrangement = Arrangement.spacedBy(DS.Spacing.md)
            ) {
                items(artifacts, key = { it.id }) { artifact ->
                    ArtifactListItem(
                        artifact = artifact,
                        onOpen = { onOpen(artifact.id) },
                        onDelete = { viewModel.delete(artifact.id) }
                    )
                }
            }
        }
    }
}

@Composable
private fun ArtifactListItem(artifact: ArtifactResponse, onOpen: () -> Unit, onDelete: () -> Unit) {
    val (color, icon) = when (artifact.artifactType) {
        "meal_plan" -> DS.Colors.featureMeals to "🍽️"
        "bedtime_routine" -> DS.Colors.featureRoutines to "🌙"
        "chore_schedule" -> DS.Colors.featureChores to "📋"
        else -> DS.Colors.featureActivities to "✨"
    }

    Card(
        onClick = onOpen,
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(DS.Radius.md)
    ) {
        Row(
            modifier = Modifier.padding(DS.Spacing.lg),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
        ) {
            Text(icon, style = DS.Typography.title)
            Column(modifier = Modifier.weight(1f)) {
                Text(artifact.title, style = DS.Typography.labelLarge, color = color)
                Text(artifact.createdAt.take(10), style = DS.Typography.caption, color = DS.Colors.textTertiary)
            }
            IconButton(onClick = onDelete) {
                Icon(Icons.Default.Delete, contentDescription = "Delete", tint = DS.Colors.textTertiary)
            }
        }
    }
}
