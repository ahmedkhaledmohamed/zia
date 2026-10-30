package com.zia.app.ui.onboarding

import android.content.Context
import android.util.AtomicFile
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.zia.app.data.api.models.*
import com.zia.app.data.repository.ProfileRepository
import com.zia.app.domain.AppSession
import dagger.hilt.android.lifecycle.HiltViewModel
import dagger.hilt.android.qualifiers.ApplicationContext
import java.io.File
import java.util.UUID
import javax.inject.Inject
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import retrofit2.HttpException

data class OnboardingState(
    val task: HouseholdContextTask? = null,
    val draft: HouseholdContextDraft? = null,
    val retainedDraft: HouseholdContextDraft? = null,
    val pending: PendingHouseholdContextSave? = null,
    val isLoading: Boolean = true,
    val isSaving: Boolean = false,
    val alreadyCompleted: Boolean = false,
    val saved: Boolean = false,
    val conflict: Boolean = false,
    val recoveryFailed: Boolean = false,
    val loadFailed: Boolean = false,
    val notice: String? = null,
    val error: String? = null
) {
    val canEdit get() = !isLoading && !isSaving && pending == null && !conflict && !recoveryFailed && !loadFailed
}

@HiltViewModel
class OnboardingViewModel @Inject constructor(
    private val profileRepository: ProfileRepository,
    private val appSession: AppSession,
    @ApplicationContext context: Context
) : ViewModel() {
    private val accountId = appSession.userId.value
    private val directory = context.noBackupFilesDir
    private val journal = AtomicFile(File(directory, "household-context/account-$accountId.json"))
    private val gson = apiGson()
    private val _state = MutableStateFlow(OnboardingState())
    val state = _state.asStateFlow()
    private var configured = false
    private var onboarding = false
    private var requestedTask: HouseholdContextTask? = null

    fun configure(task: HouseholdContextTask?, onboarding: Boolean) {
        if (configured) { if (_state.value.draft == null) load(); return }
        configured = true; this.onboarding = onboarding; requestedTask = task
        try {
            val pending = if (householdContextSaveExists(directory, accountId)) journal.openRead().use {
                PendingHouseholdContextSave.decode(it.reader().readText())
            } else null
            pending?.let { requireNotNull(it.request.requestId); requireNotNull(it.request.expectedContextRevision) }
            _state.value = _state.value.copy(task = pending?.task ?: task, pending = pending)
        } catch (_: Exception) {
            _state.value = _state.value.copy(task = task ?: HouseholdContextTask.all, recoveryFailed = true,
                error = "Couldn't read an earlier local save. Reload saved details before editing.")
        }
        load()
    }

    fun consumeSaved() { _state.value = _state.value.copy(saved = false, draft = null) }

    private fun sameAccount() { check(accountId != null && appSession.userId.value == accountId && appSession.jwt != null) }
    private fun store(value: PendingHouseholdContextSave?) {
        if (value == null) { journal.delete(); check(!householdContextSaveExists(directory, accountId)) } else {
            check(journal.baseFile.parentFile!!.isDirectory || journal.baseFile.parentFile!!.mkdirs())
            val output = journal.startWrite()
            val bytes = gson.toJson(value).toByteArray(Charsets.UTF_8)
            try {
                output.write(bytes); journal.finishWrite(output)
                check(journal.openRead().use { it.readBytes() }.contentEquals(bytes))
            }
            catch (e: Exception) { journal.failWrite(output); throw e }
        }
        _state.value = _state.value.copy(pending = value)
    }

    fun selectTask(task: HouseholdContextTask) {
        if (!_state.value.canEdit) return
        requestedTask = task; _state.value = _state.value.copy(task = task)
        load()
    }

    fun load(preserveDraft: Boolean = false, discardRecovery: Boolean = false) {
        if (_state.value.isSaving) return
        viewModelScope.launch {
            val prior = _state.value.draft
            _state.value = _state.value.copy(isLoading = true, saved = false, error = null)
            try {
                sameAccount()
                val profile = profileRepository.getProfile(forceRefresh = true).getOrThrow(); sameAccount()
                if (discardRecovery) {
                    store(null); _state.value = _state.value.copy(recoveryFailed = false, task = requestedTask)
                }
                val s = _state.value
                if (onboarding && s.pending == null && s.task == null && completed(profile)) {
                    appSession.hasCompletedOnboarding = true
                    _state.value = s.copy(isLoading = false, alreadyCompleted = true); return@launch
                }
                val task = s.task
                val request = s.pending?.request
                val shown = if (request == null) profile else profile.copy(
                    household = request.household ?: profile.household,
                    preferences = merge(profile.preferences, request.preferences), schedule = merge(profile.schedule, request.schedule))
                val draft = task?.let { HouseholdContextDraft.from(shown, it) }
                _state.value = s.copy(isLoading = false, draft = draft, conflict = false, loadFailed = false,
                    retainedDraft = if (preserveDraft) prior else s.retainedDraft,
                    notice = if (preserveDraft) "Latest details loaded. Compare your previous entries before saving." else s.notice)
            } catch (e: CancellationException) { throw e }
            catch (_: Exception) {
                _state.value = _state.value.copy(isLoading = false, loadFailed = true,
                    error = "Couldn't load editable household details. Retry before saving; saved details have not been replaced.")
            }
        }
    }

    fun edit(update: (HouseholdContextDraft) -> HouseholdContextDraft) {
        val s = _state.value
        if (s.canEdit && s.draft != null) _state.value = s.copy(draft = update(s.draft), error = null)
    }

    fun save() {
        val s = _state.value
        if (s.isLoading || s.isSaving || s.conflict || s.recoveryFailed || s.loadFailed) return
        _state.value = s.copy(isSaving = true, error = null, notice = null)
        viewModelScope.launch {
            try {
                sameAccount()
                val jwt = requireNotNull(appSession.jwt)
                val change = s.pending ?: run {
                    val draft = requireNotNull(s.draft)
                    PendingHouseholdContextSave(draft.task, draft.patch(UUID.randomUUID().toString(), onboarding || !completed(draft.original)))
                }
                store(change) // Freeze and persist the revision + operation identity BEFORE the request.
                val result = profileRepository.updateProfile(change.request, jwt).getOrThrow(); sameAccount()
                val receipt = requireNotNull(result.contextWriteReceipt)
                check(receipt.requestId == change.request.requestId)
                store(null)
                val task = requestedTask ?: change.task
                if (!receipt.isCurrent || change.task != task) {
                    _state.value = _state.value.copy(task = task, draft = HouseholdContextDraft.from(result, task), retainedDraft = s.draft,
                        notice = "Earlier save recovered. Review the latest details before continuing.")
                } else {
                    check(change.request.reviewContext.orEmpty().all { result.contextReviews?.get(it) == true })
                    check(!onboarding || completed(result))
                    if (completed(result)) appSession.hasCompletedOnboarding = true
                    _state.value = _state.value.copy(saved = true)
                }
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) {
                val status = (e as? HttpException)?.code()
                if (status == 409 || (status != null && status in 400..499 && status !in listOf(408, 429))) {
                    try { store(null) } catch (_: Exception) { _state.value = _state.value.copy(recoveryFailed = true) }
                }
                _state.value = _state.value.copy(conflict = status == 409, error = when {
                    status == 409 -> "Household details changed elsewhere. Reload the latest details; your entries remain available to compare."
                    _state.value.pending != null -> "Save isn't confirmed. Retry this same save to recover its result."
                    else -> "Check household members, ages, exclusions confirmation and bedtime before saving."
                })
            } finally { _state.value = _state.value.copy(isSaving = false) }
        }
    }
}

private fun completed(profile: ProfileResponse): Boolean = profile.preferences?.get("onboarding_completed")?.let {
    it.isJsonPrimitive && ((it.asJsonPrimitive.isBoolean && it.asBoolean) ||
        (it.asJsonPrimitive.isNumber && it.asInt != 0))
} == true
private fun merge(original: com.google.gson.JsonObject?, patch: com.google.gson.JsonObject?): com.google.gson.JsonObject? {
    if (patch == null) return original
    return (original?.deepCopy() ?: com.google.gson.JsonObject()).apply { patch.entrySet().forEach { add(it.key, it.value.deepCopy()) } }
}

fun householdContextSaveExists(directory: File, accountId: Int?): Boolean {
    val base = File(directory, "household-context/account-$accountId.json")
    return listOf(base, File(base.path + ".bak"), File(base.path + ".new")).any { it.exists() }
}
