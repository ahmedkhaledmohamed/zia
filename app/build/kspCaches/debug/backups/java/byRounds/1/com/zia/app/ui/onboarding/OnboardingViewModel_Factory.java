package com.zia.app.ui.onboarding;

import com.google.gson.Gson;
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
public final class OnboardingViewModel_Factory implements Factory<OnboardingViewModel> {
  private final Provider<ProfileRepository> profileRepositoryProvider;

  private final Provider<AppSession> appSessionProvider;

  private final Provider<Gson> gsonProvider;

  public OnboardingViewModel_Factory(Provider<ProfileRepository> profileRepositoryProvider,
      Provider<AppSession> appSessionProvider, Provider<Gson> gsonProvider) {
    this.profileRepositoryProvider = profileRepositoryProvider;
    this.appSessionProvider = appSessionProvider;
    this.gsonProvider = gsonProvider;
  }

  @Override
  public OnboardingViewModel get() {
    return newInstance(profileRepositoryProvider.get(), appSessionProvider.get(), gsonProvider.get());
  }

  public static OnboardingViewModel_Factory create(
      Provider<ProfileRepository> profileRepositoryProvider,
      Provider<AppSession> appSessionProvider, Provider<Gson> gsonProvider) {
    return new OnboardingViewModel_Factory(profileRepositoryProvider, appSessionProvider, gsonProvider);
  }

  public static OnboardingViewModel newInstance(ProfileRepository profileRepository,
      AppSession appSession, Gson gson) {
    return new OnboardingViewModel(profileRepository, appSession, gson);
  }
}
