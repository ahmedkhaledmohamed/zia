package com.zia.app.domain;

import dagger.internal.DaggerGenerated;
import dagger.internal.Factory;
import dagger.internal.QualifierMetadata;
import dagger.internal.ScopeMetadata;
import javax.annotation.processing.Generated;

@ScopeMetadata("javax.inject.Singleton")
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
public final class DeepLinkHandler_Factory implements Factory<DeepLinkHandler> {
  @Override
  public DeepLinkHandler get() {
    return newInstance();
  }

  public static DeepLinkHandler_Factory create() {
    return InstanceHolder.INSTANCE;
  }

  public static DeepLinkHandler newInstance() {
    return new DeepLinkHandler();
  }

  private static final class InstanceHolder {
    private static final DeepLinkHandler_Factory INSTANCE = new DeepLinkHandler_Factory();
  }
}
