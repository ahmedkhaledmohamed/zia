package com.zia.app.ui.chat;

import com.zia.app.data.api.ApiClient;
import com.zia.app.data.api.SseClient;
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
public final class ChatViewModel_Factory implements Factory<ChatViewModel> {
  private final Provider<SseClient> sseClientProvider;

  private final Provider<ApiClient> apiClientProvider;

  public ChatViewModel_Factory(Provider<SseClient> sseClientProvider,
      Provider<ApiClient> apiClientProvider) {
    this.sseClientProvider = sseClientProvider;
    this.apiClientProvider = apiClientProvider;
  }

  @Override
  public ChatViewModel get() {
    return newInstance(sseClientProvider.get(), apiClientProvider.get());
  }

  public static ChatViewModel_Factory create(Provider<SseClient> sseClientProvider,
      Provider<ApiClient> apiClientProvider) {
    return new ChatViewModel_Factory(sseClientProvider, apiClientProvider);
  }

  public static ChatViewModel newInstance(SseClient sseClient, ApiClient apiClient) {
    return new ChatViewModel(sseClient, apiClient);
  }
}
