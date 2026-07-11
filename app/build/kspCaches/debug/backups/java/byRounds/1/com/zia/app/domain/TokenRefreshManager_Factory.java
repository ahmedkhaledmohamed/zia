package com.zia.app.domain;

import com.zia.app.data.repository.AuthRepository;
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
public final class TokenRefreshManager_Factory implements Factory<TokenRefreshManager> {
  private final Provider<AuthRepository> authRepositoryProvider;

  private final Provider<AppSession> appSessionProvider;

  public TokenRefreshManager_Factory(Provider<AuthRepository> authRepositoryProvider,
      Provider<AppSession> appSessionProvider) {
    this.authRepositoryProvider = authRepositoryProvider;
    this.appSessionProvider = appSessionProvider;
  }

  @Override
  public TokenRefreshManager get() {
    return newInstance(authRepositoryProvider.get(), appSessionProvider.get());
  }

  public static TokenRefreshManager_Factory create(Provider<AuthRepository> authRepositoryProvider,
      Provider<AppSession> appSessionProvider) {
    return new TokenRefreshManager_Factory(authRepositoryProvider, appSessionProvider);
  }

  public static TokenRefreshManager newInstance(AuthRepository authRepository,
      AppSession appSession) {
    return new TokenRefreshManager(authRepository, appSession);
  }
}
