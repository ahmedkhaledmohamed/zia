package com.zia.app.ui.home

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.zia.app.data.api.models.WeeklyReviewResponse
import com.zia.app.data.repository.BriefingRepository
import com.zia.app.ui.theme.DS
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class WeeklyReviewViewModel @Inject constructor(
    private val briefingRepository: BriefingRepository
) : ViewModel() {

    private val _review = MutableStateFlow<WeeklyReviewResponse?>(null)
    val review: StateFlow<WeeklyReviewResponse?> = _review.asStateFlow()

    private val _isLoading = MutableStateFlow(true)
    val isLoading: StateFlow<Boolean> = _isLoading.asStateFlow()

    init {
        viewModelScope.launch {
            briefingRepository.getWeeklyReview().onSuccess { _review.value = it }
            _isLoading.value = false
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun WeeklyReviewScreen(
    onBack: () -> Unit = {},
    viewModel: WeeklyReviewViewModel = hiltViewModel()
) {
    val review by viewModel.review.collectAsState()
    val isLoading by viewModel.isLoading.collectAsState()

    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text("Weekly Review", style = DS.Typography.subtitle) },
            navigationIcon = {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                }
            }
        )

        if (isLoading) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
        } else if (review != null) {
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .verticalScroll(rememberScrollState())
                    .padding(DS.Spacing.lg),
                verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)
            ) {
                review?.weekStart?.let { start ->
                    review?.weekEnd?.let { end ->
                        Text(
                            "Week of ${start.take(10)} — ${end.take(10)}",
                            style = DS.Typography.caption,
                            color = DS.Colors.textTertiary
                        )
                    }
                }

                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(DS.Radius.md)
                ) {
                    Text(
                        text = review?.text ?: "",
                        modifier = Modifier.padding(DS.Spacing.lg),
                        style = DS.Typography.body
                    )
                }
            }
        } else {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text("📊", style = DS.Typography.displayLarge)
                    Spacer(modifier = Modifier.height(DS.Spacing.md))
                    Text("No review yet", style = DS.Typography.subtitle, color = DS.Colors.textSecondary)
                    Text("Use Zia for a week to generate your first review.", style = DS.Typography.body, color = DS.Colors.textTertiary)
                }
            }
        }
    }
}
