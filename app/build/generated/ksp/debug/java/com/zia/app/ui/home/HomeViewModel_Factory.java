package com.zia.app.ui.home;

import com.zia.app.data.repository.BriefingRepository;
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
public final class HomeViewModel_Factory implements Factory<HomeViewModel> {
  private final Provider<BriefingRepository> briefingRepositoryProvider;

  public HomeViewModel_Factory(Provider<BriefingRepository> briefingRepositoryProvider) {
    this.briefingRepositoryProvider = briefingRepositoryProvider;
  }

  @Override
  public HomeViewModel get() {
    return newInstance(briefingRepositoryProvider.get());
  }

  public static HomeViewModel_Factory create(
      Provider<BriefingRepository> briefingRepositoryProvider) {
    return new HomeViewModel_Factory(briefingRepositoryProvider);
  }

  public static HomeViewModel newInstance(BriefingRepository briefingRepository) {
    return new HomeViewModel(briefingRepository);
  }
}
