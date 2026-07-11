package com.zia.app.ui.meals;

import com.zia.app.data.repository.GroceryRepository;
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
public final class GroceryChecklistViewModel_Factory implements Factory<GroceryChecklistViewModel> {
  private final Provider<GroceryRepository> groceryRepositoryProvider;

  public GroceryChecklistViewModel_Factory(Provider<GroceryRepository> groceryRepositoryProvider) {
    this.groceryRepositoryProvider = groceryRepositoryProvider;
  }

  @Override
  public GroceryChecklistViewModel get() {
    return newInstance(groceryRepositoryProvider.get());
  }

  public static GroceryChecklistViewModel_Factory create(
      Provider<GroceryRepository> groceryRepositoryProvider) {
    return new GroceryChecklistViewModel_Factory(groceryRepositoryProvider);
  }

  public static GroceryChecklistViewModel newInstance(GroceryRepository groceryRepository) {
    return new GroceryChecklistViewModel(groceryRepository);
  }
}
