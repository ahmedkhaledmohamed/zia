package com.zia.app.data.api

import com.zia.app.data.api.models.*
import retrofit2.Response
import retrofit2.http.*

interface ApiClient {

    // Auth
    @POST("v1/auth/google")
    suspend fun signInWithGoogle(@Body body: GoogleSignInRequest): AuthResponse

    @POST("v1/auth/refresh-v2")
    suspend fun refreshToken(@Body body: RefreshTokenRequest): AuthResponse

    // Profile
    @GET("v1/memory/profile")
    suspend fun getProfile(): ProfileResponse

    @PATCH("v1/memory/profile")
    suspend fun updateProfile(@Body body: ProfilePatch, @Header("Authorization") authorization: String? = null): ProfileResponse

    // Conversations
    @GET("v1/conversations/active")
    suspend fun getActiveConversation(): ConversationResponse

    @POST("v1/conversations/new")
    suspend fun createConversation(): ConversationResponse

    @GET("v1/conversations/{id}/messages")
    suspend fun getMessages(
        @Path("id") conversationId: Int,
        @Query("limit") limit: Int = 50
    ): List<MessageResponse>

    // Artifacts
    @GET("v1/artifacts")
    suspend fun getArtifacts(
        @Query("artifact_type") type: String? = null,
        @Query("limit") limit: Int = 50
    ): List<ArtifactResponse>

    @GET("v1/artifacts/{id}")
    suspend fun getArtifact(@Path("id") artifactId: Int): ArtifactResponse

    @POST("v1/artifacts")
    suspend fun createArtifact(@Body body: ArtifactCreateRequest): ArtifactResponse

    @DELETE("v1/artifacts/{id}")
    suspend fun deleteArtifact(@Path("id") artifactId: Int): Response<Unit>

    // Dated meal weeks
    @GET("v1/meal-weeks/current")
    suspend fun getCurrentMealWeek(@Query("timezone") timezone: String): MealWeekLookup

    @GET("v1/meal-weeks/covering")
    suspend fun getMealWeekCovering(@Query("on") date: String): MealWeekLookup

    @GET("v1/meal-weeks/{startsOn}")
    suspend fun getMealWeek(@Path("startsOn") startsOn: String): MealWeekLookup

    @GET("v1/meal-weeks/recipes")
    suspend fun getWeekRecipes(@Query("servings") servings: Int, @Query("query") query: String = ""): WeekRecipeChoices

    @POST("v1/meal-weeks/preview")
    suspend fun previewMealWeek(@Body body: com.google.gson.JsonObject): MealWeekPreview

    @POST("v1/meal-weeks")
    suspend fun saveMealWeek(@Body body: com.google.gson.JsonObject): MealWeekSnapshot

    @POST("v1/meal-weeks/{id}/preview")
    suspend fun previewWeekEdit(@Path("id") artifactId: Int, @Body body: com.google.gson.JsonObject): MealWeekPreview

    @POST("v1/meal-weeks/{id}/revisions")
    suspend fun saveWeekEdit(@Path("id") artifactId: Int, @Body body: com.google.gson.JsonObject): MealWeekSnapshot

    // Briefing
    @POST("v1/briefing/daily")
    suspend fun getDailyBriefing(@Body body: BriefingRequest = BriefingRequest()): BriefingResponse

    // Grocery sessions
    @POST("v1/grocery-sessions/start")
    suspend fun startGrocerySession(@Body body: GrocerySessionCreateRequest): GrocerySessionResponse

    @GET("v1/grocery-sessions/active")
    suspend fun getActiveGrocerySession(): ActiveGrocerySessionResponse

    @GET("v1/grocery-sessions/{id}")
    suspend fun getGrocerySession(@Path("id") sessionId: Int): GrocerySessionResponse

    @POST("v1/grocery-sessions/{id}/check")
    suspend fun checkGroceryItem(
        @Path("id") sessionId: Int,
        @Body body: CheckItemRequest
    ): GroceryProgressResponse

    @POST("v1/grocery-sessions/{id}/complete")
    suspend fun completeGrocerySession(@Path("id") sessionId: Int): GroceryProgressResponse

    @POST("v1/grocery-sessions/{id}/abandon")
    suspend fun abandonGrocerySession(@Path("id") sessionId: Int): Response<Unit>

    // Routine runs
    @POST("v1/routine-runs/start")
    suspend fun startRoutineRun(@Body body: RoutineRunCreateRequest): RoutineRunResponse

    @POST("v1/routine-runs/{id}/step")
    suspend fun completeRoutineStep(
        @Path("id") runId: Int,
        @Body body: RoutineStepCompleteRequest
    ): RoutineRunResponse

    @POST("v1/routine-runs/{id}/complete")
    suspend fun completeRoutineRun(@Path("id") runId: Int): RoutineRunResponse

    @GET("v1/routine-runs/stats")
    suspend fun getRoutineStats(): RoutineStatsResponse

    // Suggestions
    @GET("v1/suggestions")
    suspend fun getSuggestions(): List<SuggestionResponse>

    @POST("v1/suggestions/dismiss")
    suspend fun dismissSuggestion(@Body body: DismissSuggestionRequest): Response<Unit>

    // Feedback
    @POST("v1/feedback/submit")
    suspend fun submitFeedback(@Body body: FeedbackSubmitRequest): FeedbackSubmitResponse

    @GET("v1/feedback/reason-tags")
    suspend fun getReasonTags(): ReasonTagsResponse

    // Usage
    @GET("v1/usage/summary")
    suspend fun getUsageSummary(@Query("period_days") days: Int = 30): UsageSummaryResponse

    // Weekly review
    @GET("v1/review/weekly")
    suspend fun getWeeklyReview(): WeeklyReviewResponse

    // Account
    @GET("v1/account/data-summary")
    suspend fun getDataSummary(): DataSummaryResponse

    @DELETE("v1/account/delete")
    suspend fun deleteAccount(): Response<Unit>

    // Households
    @POST("v1/households/upsert")
    suspend fun upsertHousehold(@Body body: HouseholdUpsertRequest): HouseholdResponse

    @GET("v1/households/me")
    suspend fun getHousehold(): HouseholdResponse

    // Push
    @POST("v1/push/register")
    suspend fun registerPushToken(@Body body: PushRegisterRequest): Response<Unit>

    // App info
    @GET("v1/app-info")
    suspend fun getAppInfo(): AppInfoResponse

    // Health
    @GET("v1/health")
    suspend fun healthCheck(): HealthResponse
}
