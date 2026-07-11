package com.zia.app.data.local;

import com.zia.app.data.local.dao.GrocerySessionDao;
import dagger.internal.DaggerGenerated;
import dagger.internal.Factory;
import dagger.internal.Preconditions;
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
public final class DatabaseModule_ProvideGrocerySessionDaoFactory implements Factory<GrocerySessionDao> {
  private final Provider<ZiaDatabase> dbProvider;

  public DatabaseModule_ProvideGrocerySessionDaoFactory(Provider<ZiaDatabase> dbProvider) {
    this.dbProvider = dbProvider;
  }

  @Override
  public GrocerySessionDao get() {
    return provideGrocerySessionDao(dbProvider.get());
  }

  public static DatabaseModule_ProvideGrocerySessionDaoFactory create(
      Provider<ZiaDatabase> dbProvider) {
    return new DatabaseModule_ProvideGrocerySessionDaoFactory(dbProvider);
  }

  public static GrocerySessionDao provideGrocerySessionDao(ZiaDatabase db) {
    return Preconditions.checkNotNullFromProvides(DatabaseModule.INSTANCE.provideGrocerySessionDao(db));
  }
}
