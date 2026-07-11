package com.zia.app.data.api;

import com.google.gson.Gson;
import com.zia.app.domain.AppSession;
import dagger.internal.DaggerGenerated;
import dagger.internal.Factory;
import dagger.internal.QualifierMetadata;
import dagger.internal.ScopeMetadata;
import javax.annotation.processing.Generated;
import javax.inject.Provider;
import okhttp3.OkHttpClient;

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
public final class SseClient_Factory implements Factory<SseClient> {
  private final Provider<OkHttpClient> okHttpClientProvider;

  private final Provider<AppSession> appSessionProvider;

  private final Provider<Gson> gsonProvider;

  public SseClient_Factory(Provider<OkHttpClient> okHttpClientProvider,
      Provider<AppSession> appSessionProvider, Provider<Gson> gsonProvider) {
    this.okHttpClientProvider = okHttpClientProvider;
    this.appSessionProvider = appSessionProvider;
    this.gsonProvider = gsonProvider;
  }

  @Override
  public SseClient get() {
    return newInstance(okHttpClientProvider.get(), appSessionProvider.get(), gsonProvider.get());
  }

  public static SseClient_Factory create(Provider<OkHttpClient> okHttpClientProvider,
      Provider<AppSession> appSessionProvider, Provider<Gson> gsonProvider) {
    return new SseClient_Factory(okHttpClientProvider, appSessionProvider, gsonProvider);
  }

  public static SseClient newInstance(OkHttpClient okHttpClient, AppSession appSession, Gson gson) {
    return new SseClient(okHttpClient, appSession, gson);
  }
}
