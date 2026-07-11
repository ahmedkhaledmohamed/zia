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
public final class GroceryRepository_Factory implements Factory<GroceryRepository> {
  private final Provider<ApiClient> apiClientProvider;

  public GroceryRepository_Factory(Provider<ApiClient> apiClientProvider) {
    this.apiClientProvider = apiClientProvider;
  }

  @Override
  public GroceryRepository get() {
    return newInstance(apiClientProvider.get());
  }

  public static GroceryRepository_Factory create(Provider<ApiClient> apiClientProvider) {
    return new GroceryRepository_Factory(apiClientProvider);
  }

  public static GroceryRepository newInstance(ApiClient apiClient) {
    return new GroceryRepository(apiClient);
  }
}
