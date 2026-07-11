package com.zia.app.data.local;

import com.zia.app.data.local.dao.ArtifactDao;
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
public final class DatabaseModule_ProvideArtifactDaoFactory implements Factory<ArtifactDao> {
  private final Provider<ZiaDatabase> dbProvider;

  public DatabaseModule_ProvideArtifactDaoFactory(Provider<ZiaDatabase> dbProvider) {
    this.dbProvider = dbProvider;
  }

  @Override
  public ArtifactDao get() {
    return provideArtifactDao(dbProvider.get());
  }

  public static DatabaseModule_ProvideArtifactDaoFactory create(Provider<ZiaDatabase> dbProvider) {
    return new DatabaseModule_ProvideArtifactDaoFactory(dbProvider);
  }

  public static ArtifactDao provideArtifactDao(ZiaDatabase db) {
    return Preconditions.checkNotNullFromProvides(DatabaseModule.INSTANCE.provideArtifactDao(db));
  }
}
