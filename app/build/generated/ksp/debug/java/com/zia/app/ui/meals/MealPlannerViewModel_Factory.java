package com.zia.app.ui.meals;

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
public final class MealPlannerViewModel_Factory implements Factory<MealPlannerViewModel> {
  private final Provider<SseClient> sseClientProvider;

  private final Provider<ArtifactRepository> artifactRepositoryProvider;

  public MealPlannerViewModel_Factory(Provider<SseClient> sseClientProvider,
      Provider<ArtifactRepository> artifactRepositoryProvider) {
    this.sseClientProvider = sseClientProvider;
    this.artifactRepositoryProvider = artifactRepositoryProvider;
  }

  @Override
  public MealPlannerViewModel get() {
    return newInstance(sseClientProvider.get(), artifactRepositoryProvider.get());
  }

  public static MealPlannerViewModel_Factory create(Provider<SseClient> sseClientProvider,
      Provider<ArtifactRepository> artifactRepositoryProvider) {
    return new MealPlannerViewModel_Factory(sseClientProvider, artifactRepositoryProvider);
  }

  public static MealPlannerViewModel newInstance(SseClient sseClient,
      ArtifactRepository artifactRepository) {
    return new MealPlannerViewModel(sseClient, artifactRepository);
  }
}
