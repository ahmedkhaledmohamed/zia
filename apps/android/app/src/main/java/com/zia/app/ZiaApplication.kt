package com.zia.app

import android.app.Application
import com.zia.app.service.NotificationScheduler
import dagger.hilt.android.HiltAndroidApp
import javax.inject.Inject

@HiltAndroidApp
class ZiaApplication : Application() {

    @Inject lateinit var notificationScheduler: NotificationScheduler

    override fun onCreate() {
        super.onCreate()
        notificationScheduler.createChannels()
    }
}
