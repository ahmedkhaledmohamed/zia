package com.zia.app.domain;

import android.content.Context;
import dagger.internal.DaggerGenerated;
import dagger.internal.Factory;
import dagger.internal.QualifierMetadata;
import dagger.internal.ScopeMetadata;
import javax.annotation.processing.Generated;
import javax.inject.Provider;

@ScopeMetadata("javax.inject.Singleton")
@QualifierMetadata("dagger.hilt.android.qualifiers.ApplicationContext")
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
public final class AppSession_Factory implements Factory<AppSession> {
  private final Provider<Context> contextProvider;

  public AppSession_Factory(Provider<Context> contextProvider) {
    this.contextProvider = contextProvider;
  }

  @Override
  public AppSession get() {
    return newInstance(contextProvider.get());
  }

  public static AppSession_Factory create(Provider<Context> contextProvider) {
    return new AppSession_Factory(contextProvider);
  }

  public static AppSession newInstance(Context context) {
    return new AppSession(context);
  }
}
