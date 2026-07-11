package com.zia.app.data.local;

import com.zia.app.data.local.dao.BriefingDao;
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
public final class DatabaseModule_ProvideBriefingDaoFactory implements Factory<BriefingDao> {
  private final Provider<ZiaDatabase> dbProvider;

  public DatabaseModule_ProvideBriefingDaoFactory(Provider<ZiaDatabase> dbProvider) {
    this.dbProvider = dbProvider;
  }

  @Override
  public BriefingDao get() {
    return provideBriefingDao(dbProvider.get());
  }

  public static DatabaseModule_ProvideBriefingDaoFactory create(Provider<ZiaDatabase> dbProvider) {
    return new DatabaseModule_ProvideBriefingDaoFactory(dbProvider);
  }

  public static BriefingDao provideBriefingDao(ZiaDatabase db) {
    return Preconditions.checkNotNullFromProvides(DatabaseModule.INSTANCE.provideBriefingDao(db));
  }
}
