package com.zia.app.data.repository;

import com.zia.app.data.api.ApiClient;
import com.zia.app.data.local.dao.BriefingDao;
import com.zia.app.data.local.dao.SuggestionDao;
import dagger.internal.DaggerGenerated;
import dagger.internal.Factory;
import dagger.internal.QualifierMetadata;
import dagger.internal.ScopeMetadata;
import javax.annotation.processing.Generated;
import javax.inject.Provider;

@ScopeMetadata("javax.inject.Singleton")
@QualifierMetadata
@DaggerGenerated
@Generated(
    value = "dagger.internal.codegen.ComponentProcessor",
    comments = "https://dagger.dev"
)
@SuppressWarnings({
    "unchecked",
    "rawtypes",
    "KotlinInternal",
    "KotlinInternalInJava",
    "cast",
    "deprecation",
    "nullness:initialization.field.uninitialized"
})
public final class BriefingRepository_Factory implements Factory<BriefingRepository> {
  private final Provider<ApiClient> apiClientProvider;

  private final Provider<BriefingDao> briefingDaoProvider;

  private final Provider<SuggestionDao> suggestionDaoProvider;

  public BriefingRepository_Factory(Provider<ApiClient> apiClientProvider,
      Provider<BriefingDao> briefingDaoProvider, Provider<SuggestionDao> suggestionDaoProvider) {
    this.apiClientProvider = apiClientProvider;
    this.briefingDaoProvider = briefingDaoProvider;
    this.suggestionDaoProvider = suggestionDaoProvider;
  }

  @Override
  public BriefingRepository get() {
    return newInstance(apiClientProvider.get(), briefingDaoProvider.get(), suggestionDaoProvider.get());
  }

  public static BriefingRepository_Factory create(Provider<ApiClient> apiClientProvider,
      Provider<BriefingDao> briefingDaoProvider, Provider<SuggestionDao> suggestionDaoProvider) {
    return new BriefingRepository_Factory(apiClientProvider, briefingDaoProvider, suggestionDaoProvider);
  }

  public static BriefingRepository newInstance(ApiClient apiClient, BriefingDao briefingDao,
      SuggestionDao suggestionDao) {
    return new BriefingRepository(apiClient, briefingDao, suggestionDao);
  }
}
