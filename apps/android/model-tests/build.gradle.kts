plugins {
    kotlin("jvm") version "2.1.0"
}
repositories { mavenCentral() }
dependencies {
    implementation("com.google.code.gson:gson:2.11.0")
    testImplementation("junit:junit:4.13.2")
}
kotlin { jvmToolchain(17) }
sourceSets {
    main {
        kotlin.setSrcDirs(listOf("../app/src/main/java/com/zia/app/data/api/models"))
    }
    test {
        resources.srcDir("../../../contracts/fixtures")
    }
}
