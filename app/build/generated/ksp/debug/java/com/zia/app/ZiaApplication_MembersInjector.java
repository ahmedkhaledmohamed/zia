package com.zia.app;

import com.zia.app.service.NotificationScheduler;
import dagger.MembersInjector;
import dagger.internal.DaggerGenerated;
import dagger.internal.InjectedFieldSignature;
import dagger.internal.QualifierMetadata;
import javax.annotation.processing.Generated;
import javax.inject.Provider;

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
public final class ZiaApplication_MembersInjector implements MembersInjector<ZiaApplication> {
  private final Provider<NotificationScheduler> notificationSchedulerProvider;

  public ZiaApplication_MembersInjector(
      Provider<NotificationScheduler> notificationSchedulerProvider) {
    this.notificationSchedulerProvider = notificationSchedulerProvider;
  }

  public static MembersInjector<ZiaApplication> create(
      Provider<NotificationScheduler> notificationSchedulerProvider) {
    return new ZiaApplication_MembersInjector(notificationSchedulerProvider);
  }

  @Override
  public void injectMembers(ZiaApplication instance) {
    injectNotificationScheduler(instance, notificationSchedulerProvider.get());
  }

  @InjectedFieldSignature("com.zia.app.ZiaApplication.notificationScheduler")
  public static void injectNotificationScheduler(ZiaApplication instance,
      NotificationScheduler notificationScheduler) {
    instance.notificationScheduler = notificationScheduler;
  }
}
