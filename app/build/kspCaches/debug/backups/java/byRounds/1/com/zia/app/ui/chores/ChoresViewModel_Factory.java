package com.zia.app.ui.chores;

import com.zia.app.data.api.SseClient;
import com.zia.app.data.repository.ArtifactRepository;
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
public final class ChoresViewModel_Factory implements Factory<ChoresViewModel> {
  private final Provider<SseClient> sseClientProvider;

  private final Provider<ArtifactRepository> artifactRepositoryProvider;

  public ChoresViewModel_Factory(Provider<SseClient> sseClientProvider,
      Provider<ArtifactRepository> artifactRepositoryProvider) {
    this.sseClientProvider = sseClientProvider;
    this.artifactRepositoryProvider = artifactRepositoryProvider;
  }

  @Override
  public ChoresViewModel get() {
    return newInstance(sseClientProvider.get(), artifactRepositoryProvider.get());
  }

  public static ChoresViewModel_Factory create(Provider<SseClient> sseClientProvider,
      Provider<ArtifactRepository> artifactRepositoryProvider) {
    return new ChoresViewModel_Factory(sseClientProvider, artifactRepositoryProvider);
  }

  public static ChoresViewModel newInstance(SseClient sseClient,
      ArtifactRepository artifactRepository) {
    return new ChoresViewModel(sseClient, artifactRepository);
  }
}
