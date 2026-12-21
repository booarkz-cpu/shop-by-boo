plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "shop.remnawave.user"
    sourceSets.named("main") {
        kotlin.directories.add(rootProject.file("../../../packages/android-update/src/main/java").path)
    }
    sourceSets.named("test") {
        kotlin.directories.add(rootProject.file("../../../packages/android-update/src/test/java").path)
    }
    // Compile against API 37.1 without changing runtime targetSdk.
    compileSdk {
        version = release(37) {
            minorApiLevel = 1
        }
    }
    defaultConfig {
        applicationId = "shop.remnawave.user"
        minSdk = 26
        targetSdk = 36
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        versionCode = 3950
        versionName = "3.9.5"
        // Historical compatibility marker: versionName = "2.9.0"
        // Firebase client identifiers for FCM push (public values, not secrets).
        // Empty values build the app without push; see docs/ru/PUSH_NOTIFICATIONS_CURRENT.md.
        fun firebase(name: String): String =
            ((project.findProperty("corgi.firebase.$name") as String?) ?: System.getenv("CORGI_FIREBASE_${name.uppercase()}") ?: "")
                .replace("\\", "").replace("\"", "")
        buildConfigField("String", "FIREBASE_APP_ID", "\"${firebase("app_id")}\"")
        buildConfigField("String", "FIREBASE_API_KEY", "\"${firebase("api_key")}\"")
        buildConfigField("String", "FIREBASE_PROJECT_ID", "\"${firebase("project_id")}\"")
        buildConfigField("String", "FIREBASE_SENDER_ID", "\"${firebase("sender_id")}\"")
        // Shop address baked into the build: the sign-in screen then has no «Адрес магазина» field.
        // -Pcorgi.shop_url=https://api.example.com or CORGI_SHOP_URL; empty keeps the field.
        val shopUrl = ((project.findProperty("corgi.shop_url") as String?) ?: System.getenv("CORGI_SHOP_URL") ?: "")
            .trim().trimEnd('/').replace("\\", "").replace("\"", "")
        require(shopUrl.isEmpty() || shopUrl.startsWith("https://")) { "corgi.shop_url must start with https://" }
        buildConfigField("String", "SHOP_URL", "\"$shopUrl\"")
        // Certificate pins of the shop API (base64 SHA-256 of SPKI, comma separated); empty — no pinning.
        val pins = ((project.findProperty("corgi.pins") as String?) ?: System.getenv("CORGI_PINS") ?: "").replace("\"", "").replace("\\", "")
        require(pins.isEmpty() || shopUrl.isNotEmpty()) { "corgi.pins needs corgi.shop_url" }
        buildConfigField("String", "CERT_PINS", "\"$pins\"")
    }
    buildFeatures {
        compose = true
        buildConfig = true
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    packaging {
        resources.excludes += "/META-INF/{AL2.0,LGPL2.1}"
        // gomobile already stripped this library. Preserve the bytes recorded by the AAR build.
        jniLibs.keepDebugSymbols += "**/libgojni.so"
    }
    // JVM unit tests (app/src/test): Android stubs return defaults; org.json is the real library.
    testOptions { unitTests.isReturnDefaultValues = true }
    signingConfigs {
        create("shopRelease") {
            val store = System.getenv("ANDROID_KEYSTORE")
            if (!store.isNullOrBlank()) {
                storeFile = file(store)
                storePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("ANDROID_KEY_ALIAS")
                keyPassword = System.getenv("ANDROID_KEY_PASSWORD")
            }
        }
    }
    buildTypes {
        debug {
            applicationIdSuffix = ".preview"
            versionNameSuffix = "-preview"
        }
        release {
            isMinifyEnabled = false
            if (!System.getenv("ANDROID_KEYSTORE").isNullOrBlank()) signingConfig = signingConfigs.getByName("shopRelease")
        }
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2026.12.00")
    implementation(composeBom)
    implementation("androidx.activity:activity-compose:1.13.0")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    // Icons of the layout buttons and tabs (services/backend/app/mobile_layout.py ICONS).
    implementation("androidx.compose.material:material-icons-extended")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.biometric:biometric:1.4.0")
    // FCM without the google-services plugin: FirebaseApp is initialised from BuildConfig.
    implementation("com.google.firebase:firebase-messaging:26.0.3")
    // Passkeys: Credential Manager (Play services provider for Android 9-13, platform on 14+).
    implementation("androidx.credentials:credentials:1.6.0")
    implementation("androidx.credentials:credentials-play-services-auth:1.6.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.11.0")
    // Play Integrity of sign-ins (MOBILE_INTEGRITY_MODE on the shop); idle when the shop does not ask.
    implementation("com.google.android.play:integrity:1.6.0")
    // Embedded VPN engine (Xray-core via libv2ray.aar, scripts/mobile/build-xray-aar.sh). Optional:
    // without it the app hands the subscription to Happ, v2rayNG or Hiddify.
    if (file("libs/libv2ray.aar").exists()) implementation(files("libs/libv2ray.aar"))
    // UI tests (app/src/androidTest): Compose testing on the demo mode of the debug build.
    androidTestImplementation(composeBom)
    androidTestImplementation("androidx.compose.ui:ui-test-junit4")
    androidTestImplementation("androidx.test.ext:junit:1.3.0")
    androidTestImplementation("androidx.test:runner:1.7.0")
    androidTestImplementation("androidx.test:core-ktx:1.7.0")
    debugImplementation("androidx.compose.ui:ui-test-manifest")
    // JVM unit tests of the VPN configs (app/src/test).
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20261213")
}
