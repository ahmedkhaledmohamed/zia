package com.zia.app.ui.routines;

import com.zia.app.data.api.SseClient;
import com.zia.app.data.repository.ArtifactRepository;
import com.zia.app.data.repository.RoutineRepository;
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
public final class RoutineViewModel_Factory implements Factory<RoutineViewModel> {
  private final Provider<SseClient> sseClientProvider;

  private final Provider<ArtifactRepository> artifactRepositoryProvider;

  private final Provider<RoutineRepository> routineRepositoryProvider;

  public RoutineViewModel_Factory(Provider<SseClient> sseClientProvider,
      Provider<ArtifactRepository> artifactRepositoryProvider,
      Provider<RoutineRepository> routineRepositoryProvider) {
    this.sseClientProvider = sseClientProvider;
    this.artifactRepositoryProvider = artifactRepositoryProvider;
    this.routineRepositoryProvider = routineRepositoryProvider;
  }

  @Override
  public RoutineViewModel get() {
    return newInstance(sseClientProvider.get(), artifactRepositoryProvider.get(), routineRepositoryProvider.get());
  }

  public static RoutineViewModel_Factory create(Provider<SseClient> sseClientProvider,
      Provider<ArtifactRepository> artifactRepositoryProvider,
      Provider<RoutineRepository> routineRepositoryProvider) {
    return new RoutineViewModel_Factory(sseClientProvider, artifactRepositoryProvider, routineRepositoryProvider);
  }

  public static RoutineViewModel newInstance(SseClient sseClient,
      ArtifactRepository artifactRepository, RoutineRepository routineRepository) {
    return new RoutineViewModel(sseClient, artifactRepository, routineRepository);
  }
}
