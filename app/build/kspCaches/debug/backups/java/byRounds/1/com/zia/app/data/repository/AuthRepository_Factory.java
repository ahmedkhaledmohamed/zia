package com.zia.app.data.repository;

import com.zia.app.data.api.ApiClient;
import com.zia.app.domain.AppSession;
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
public final class AuthRepository_Factory implements Factory<AuthRepository> {
  private final Provider<ApiClient> apiClientProvider;

  private final Provider<AppSession> appSessionProvider;

  public AuthRepository_Factory(Provider<ApiClient> apiClientProvider,
      Provider<AppSession> appSessionProvider) {
    this.apiClientProvider = apiClientProvider;
    this.appSessionProvider = appSessionProvider;
  }

  @Override
  public AuthRepository get() {
    return newInstance(apiClientProvider.get(), appSessionProvider.get());
  }

  public static AuthRepository_Factory create(Provider<ApiClient> apiClientProvider,
      Provider<AppSession> appSessionProvider) {
    return new AuthRepository_Factory(apiClientProvider, appSessionProvider);
  }

  public static AuthRepository newInstance(ApiClient apiClient, AppSession appSession) {
    return new AuthRepository(apiClient, appSession);
  }
}
