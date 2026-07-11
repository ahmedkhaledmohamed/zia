package com.zia.app.data.repository;

import com.zia.app.data.api.ApiClient;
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
public final class RoutineRepository_Factory implements Factory<RoutineRepository> {
  private final Provider<ApiClient> apiClientProvider;

  public RoutineRepository_Factory(Provider<ApiClient> apiClientProvider) {
    this.apiClientProvider = apiClientProvider;
  }

  @Override
  public RoutineRepository get() {
    return newInstance(apiClientProvider.get());
  }

  public static RoutineRepository_Factory create(Provider<ApiClient> apiClientProvider) {
    return new RoutineRepository_Factory(apiClientProvider);
  }

  public static RoutineRepository newInstance(ApiClient apiClient) {
    return new RoutineRepository(apiClient);
  }
}
