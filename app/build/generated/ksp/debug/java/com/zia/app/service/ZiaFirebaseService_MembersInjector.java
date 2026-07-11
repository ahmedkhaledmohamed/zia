package com.zia.app.service;

import com.zia.app.data.api.ApiClient;
import com.zia.app.domain.AppSession;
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
public final class ZiaFirebaseService_MembersInjector implements MembersInjector<ZiaFirebaseService> {
  private final Provider<ApiClient> apiClientProvider;

  private final Provider<AppSession> appSessionProvider;

  public ZiaFirebaseService_MembersInjector(Provider<ApiClient> apiClientProvider,
      Provider<AppSession> appSessionProvider) {
    this.apiClientProvider = apiClientProvider;
    this.appSessionProvider = appSessionProvider;
  }

  public static MembersInjector<ZiaFirebaseService> create(Provider<ApiClient> apiClientProvider,
      Provider<AppSession> appSessionProvider) {
    return new ZiaFirebaseService_MembersInjector(apiClientProvider, appSessionProvider);
  }

  @Override
  public void injectMembers(ZiaFirebaseService instance) {
    injectApiClient(instance, apiClientProvider.get());
    injectAppSession(instance, appSessionProvider.get());
  }

  @InjectedFieldSignature("com.zia.app.service.ZiaFirebaseService.apiClient")
  public static void injectApiClient(ZiaFirebaseService instance, ApiClient apiClient) {
    instance.apiClient = apiClient;
  }

  @InjectedFieldSignature("com.zia.app.service.ZiaFirebaseService.appSession")
  public static void injectAppSession(ZiaFirebaseService instance, AppSession appSession) {
    instance.appSession = appSession;
  }
}
