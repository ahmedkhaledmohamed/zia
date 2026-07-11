package com.zia.app.ui.auth;

import com.zia.app.data.api.ApiClient;
import com.zia.app.domain.AppSession;
import dagger.internal.DaggerGenerated;
import dagger.internal.Factory;
import dagger.internal.QualifierMetadata;
import dagger.internal.ScopeMetadata;
import javax.annotation.processing.Generated;
import javax.inject.Provider;

@ScopeMetadata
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
public final class AuthViewModel_Factory implements Factory<AuthViewModel> {
  private final Provider<ApiClient> apiClientProvider;

  private final Provider<AppSession> appSessionProvider;

  public AuthViewModel_Factory(Provider<ApiClient> apiClientProvider,
      Provider<AppSession> appSessionProvider) {
    this.apiClientProvider = apiClientProvider;
    this.appSessionProvider = appSessionProvider;
  }

  @Override
  public AuthViewModel get() {
    return newInstance(apiClientProvider.get(), appSessionProvider.get());
  }

  public static AuthViewModel_Factory create(Provider<ApiClient> apiClientProvider,
      Provider<AppSession> appSessionProvider) {
    return new AuthViewModel_Factory(apiClientProvider, appSessionProvider);
  }

  public static AuthViewModel newInstance(ApiClient apiClient, AppSession appSession) {
    return new AuthViewModel(apiClient, appSession);
  }
}
