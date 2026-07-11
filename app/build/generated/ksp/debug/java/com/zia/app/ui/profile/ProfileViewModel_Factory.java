package com.zia.app.ui.profile;

import com.zia.app.data.api.ApiClient;
import com.zia.app.data.repository.ArtifactRepository;
import com.zia.app.data.repository.ProfileRepository;
import com.zia.app.domain.AppSession;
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
public final class ProfileViewModel_Factory implements Factory<ProfileViewModel> {
  private final Provider<ProfileRepository> profileRepositoryProvider;

  private final Provider<ArtifactRepository> artifactRepositoryProvider;

  private final Provider<ApiClient> apiClientProvider;

  private final Provider<AppSession> appSessionProvider;

  public ProfileViewModel_Factory(Provider<ProfileRepository> profileRepositoryProvider,
      Provider<ArtifactRepository> artifactRepositoryProvider,
      Provider<ApiClient> apiClientProvider, Provider<AppSession> appSessionProvider) {
    this.profileRepositoryProvider = profileRepositoryProvider;
    this.artifactRepositoryProvider = artifactRepositoryProvider;
    this.apiClientProvider = apiClientProvider;
    this.appSessionProvider = appSessionProvider;
  }

  @Override
  public ProfileViewModel get() {
    return newInstance(profileRepositoryProvider.get(), artifactRepositoryProvider.get(), apiClientProvider.get(), appSessionProvider.get());
  }

  public static ProfileViewModel_Factory create(
      Provider<ProfileRepository> profileRepositoryProvider,
      Provider<ArtifactRepository> artifactRepositoryProvider,
      Provider<ApiClient> apiClientProvider, Provider<AppSession> appSessionProvider) {
    return new ProfileViewModel_Factory(profileRepositoryProvider, artifactRepositoryProvider, apiClientProvider, appSessionProvider);
  }

  public static ProfileViewModel newInstance(ProfileRepository profileRepository,
      ArtifactRepository artifactRepository, ApiClient apiClient, AppSession appSession) {
    return new ProfileViewModel(profileRepository, artifactRepository, apiClient, appSession);
  }
}
