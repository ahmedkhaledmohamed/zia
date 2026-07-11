package com.zia.app.data.local;

import com.zia.app.data.local.dao.SuggestionDao;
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
public final class DatabaseModule_ProvideSuggestionDaoFactory implements Factory<SuggestionDao> {
  private final Provider<ZiaDatabase> dbProvider;

  public DatabaseModule_ProvideSuggestionDaoFactory(Provider<ZiaDatabase> dbProvider) {
    this.dbProvider = dbProvider;
  }

  @Override
  public SuggestionDao get() {
    return provideSuggestionDao(dbProvider.get());
  }

  public static DatabaseModule_ProvideSuggestionDaoFactory create(
      Provider<ZiaDatabase> dbProvider) {
    return new DatabaseModule_ProvideSuggestionDaoFactory(dbProvider);
  }

  public static SuggestionDao provideSuggestionDao(ZiaDatabase db) {
    return Preconditions.checkNotNullFromProvides(DatabaseModule.INSTANCE.provideSuggestionDao(db));
  }
}
