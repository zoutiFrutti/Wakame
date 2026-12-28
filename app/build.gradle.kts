plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "io.github.zoutifrutti.remanence"
    compileSdk = 36

    defaultConfig {
        applicationId = "io.github.zoutifrutti.remanence"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "0.1.0"
    }

    signingConfigs {
        // Clé de test, publique exprès : elle permet d'installer une version de test
        // par-dessus la précédente. Ne jamais signer une vraie sortie avec.
        getByName("debug") {
            storeFile = rootProject.file("signing/test.keystore")
            storePassword = "android"
            keyAlias = "test"
            keyPassword = "android"
        }
    }

    buildTypes {
        debug {
            applicationIdSuffix = ".test"
            versionNameSuffix = "-test"
        }
        release {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    // F-Droid : pas de bloc chiffré de dépendances dans l'APK
    dependenciesInfo {
        includeInApk = false
        includeInBundle = false
    }
}

kotlin {
    compilerOptions {
        jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17)
    }
}

// Aucune dépendance : uniquement le SDK Android et la bibliothèque standard Kotlin.
