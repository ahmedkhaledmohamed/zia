package com.zia.app.data.repository;

import com.google.gson.Gson;
import com.zia.app.data.api.ApiClient;
import com.zia.app.data.local.dao.ArtifactDao;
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
public final class ArtifactRepository_Factory implements Factory<ArtifactRepository> {
  private final Provider<ApiClient> apiClientProvider;

  private final Provider<ArtifactDao> artifactDaoProvider;

  private final Provider<Gson> gsonProvider;

  public ArtifactRepository_Factory(Provider<ApiClient> apiClientProvider,
      Provider<ArtifactDao> artifactDaoProvider, Provider<Gson> gsonProvider) {
    this.apiClientProvider = apiClientProvider;
    this.artifactDaoProvider = artifactDaoProvider;
    this.gsonProvider = gsonProvider;
  }

  @Override
  public ArtifactRepository get() {
    return newInstance(apiClientProvider.get(), artifactDaoProvider.get(), gsonProvider.get());
  }

  public static ArtifactRepository_Factory create(Provider<ApiClient> apiClientProvider,
      Provider<ArtifactDao> artifactDaoProvider, Provider<Gson> gsonProvider) {
    return new ArtifactRepository_Factory(apiClientProvider, artifactDaoProvider, gsonProvider);
  }

  public static ArtifactRepository newInstance(ApiClient apiClient, ArtifactDao artifactDao,
      Gson gson) {
    return new ArtifactRepository(apiClient, artifactDao, gson);
  }
}
