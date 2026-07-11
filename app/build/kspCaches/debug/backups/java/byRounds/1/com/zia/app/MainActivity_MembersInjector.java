package com.zia.app;

import com.zia.app.domain.AppSession;
import com.zia.app.domain.TokenRefreshManager;
import dagger.MembersInjector;
import dagger.internal.DaggerGenerated;
import dagger.internal.InjectedFieldSignature;
import dagger.internal.QualifierMetadata;
import javax.annotation.processing.Generated;
import javax.inject.Provider;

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
public final class MainActivity_MembersInjector implements MembersInjector<MainActivity> {
  private final Provider<AppSession> appSessionProvider;

  private final Provider<TokenRefreshManager> tokenRefreshManagerProvider;

  public MainActivity_MembersInjector(Provider<AppSession> appSessionProvider,
      Provider<TokenRefreshManager> tokenRefreshManagerProvider) {
    this.appSessionProvider = appSessionProvider;
    this.tokenRefreshManagerProvider = tokenRefreshManagerProvider;
  }

  public static MembersInjector<MainActivity> create(Provider<AppSession> appSessionProvider,
      Provider<TokenRefreshManager> tokenRefreshManagerProvider) {
    return new MainActivity_MembersInjector(appSessionProvider, tokenRefreshManagerProvider);
  }

  @Override
  public void injectMembers(MainActivity instance) {
    injectAppSession(instance, appSessionProvider.get());
    injectTokenRefreshManager(instance, tokenRefreshManagerProvider.get());
  }

  @InjectedFieldSignature("com.zia.app.MainActivity.appSession")
  public static void injectAppSession(MainActivity instance, AppSession appSession) {
    instance.appSession = appSession;
  }

  @InjectedFieldSignature("com.zia.app.MainActivity.tokenRefreshManager")
  public static void injectTokenRefreshManager(MainActivity instance,
      TokenRefreshManager tokenRefreshManager) {
    instance.tokenRefreshManager = tokenRefreshManager;
  }
}
