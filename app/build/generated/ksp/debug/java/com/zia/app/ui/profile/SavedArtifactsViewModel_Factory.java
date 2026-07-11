package com.zia.app.ui.profile;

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
public final class SavedArtifactsViewModel_Factory implements Factory<SavedArtifactsViewModel> {
  private final Provider<ArtifactRepository> artifactRepositoryProvider;

  public SavedArtifactsViewModel_Factory(Provider<ArtifactRepository> artifactRepositoryProvider) {
    this.artifactRepositoryProvider = artifactRepositoryProvider;
  }

  @Override
  public SavedArtifactsViewModel get() {
    return newInstance(artifactRepositoryProvider.get());
  }

  public static SavedArtifactsViewModel_Factory create(
      Provider<ArtifactRepository> artifactRepositoryProvider) {
    return new SavedArtifactsViewModel_Factory(artifactRepositoryProvider);
  }

  public static SavedArtifactsViewModel newInstance(ArtifactRepository artifactRepository) {
    return new SavedArtifactsViewModel(artifactRepository);
  }
}
