package com.zia.app.data.api;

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
public final class AuthInterceptor_Factory implements Factory<AuthInterceptor> {
  private final Provider<AppSession> appSessionProvider;

  public AuthInterceptor_Factory(Provider<AppSession> appSessionProvider) {
    this.appSessionProvider = appSessionProvider;
  }

  @Override
  public AuthInterceptor get() {
    return newInstance(appSessionProvider.get());
  }

  public static AuthInterceptor_Factory create(Provider<AppSession> appSessionProvider) {
    return new AuthInterceptor_Factory(appSessionProvider);
  }

  public static AuthInterceptor newInstance(AppSession appSession) {
    return new AuthInterceptor(appSession);
  }
}
