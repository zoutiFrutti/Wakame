// Rémanence, looper à bande pour l'ambient.
// Copyright (C) 2026 Zout
// Logiciel libre, GNU GPL v3 ou ultérieure. Voir LICENSE.
package io.github.zoutifrutti.remanence

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.util.Base64
import android.view.WindowInsets
import android.view.WindowManager
import android.webkit.JavascriptInterface
import android.webkit.PermissionRequest
import android.webkit.RenderProcessGoneDetail
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import android.widget.Toast
import java.io.ByteArrayInputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.io.OutputStream

/**
 * L'interface et le moteur audio sont dans assets/index.html.
 * Cette activité leur donne ce qu'une page n'a pas : micro, fichiers, écran allumé, priorité audio.
 */
class MainActivity : Activity() {

    private lateinit var root: FrameLayout
    private lateinit var web: WebView
    private lateinit var audio: AudioManager

    private var micRequest: PermissionRequest? = null
    private var fileCallback: ValueCallback<Array<Uri>>? = null
    private val takeFile: File by lazy { File(cacheDir, "capture.wav") }

    private val focus: AudioFocusRequest by lazy {
        AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                    .build()
            )
            .setOnAudioFocusChangeListener { change ->
                // Un appel ou une autre appli prend le son : on se met en pause.
                if (change == AudioManager.AUDIOFOCUS_LOSS || change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT) pausePage()
            }
            .build()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        audio = getSystemService(AudioManager::class.java)
        volumeControlStream = AudioManager.STREAM_MUSIC

        root = FrameLayout(this)
        root.setBackgroundColor(Color.BLACK)
        root.setOnApplyWindowInsetsListener { view, insets ->
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                val b = insets.getInsets(
                    WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout() or WindowInsets.Type.ime()
                )
                view.setPadding(b.left, b.top, b.right, b.bottom)
                WindowInsets.CONSUMED
            } else {
                insets // avant Android 11, le système place déjà la vue entre les barres
            }
        }
        setContentView(root)
        openPage()
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun openPage() {
        web = WebView(this)
        web.setBackgroundColor(Color.BLACK)
        web.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            mediaPlaybackRequiresUserGesture = false
            allowFileAccess = false
            textZoom = 100
        }
        web.webViewClient = Pages()
        web.webChromeClient = Asks()
        web.addJavascriptInterface(Bridge(), "RemanenceApp")
        root.addView(web, FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT))
        web.loadUrl(HOME)
    }

    private fun js(code: String) = web.evaluateJavascript(code, null)

    private fun pausePage() = js("window.remanence && window.remanence.pause()")

    override fun onStop() {
        // V0.1 : pas de lecture en arrière-plan, donc ni micro ni son une fois l'appli quittée.
        pausePage()
        super.onStop()
    }

    override fun onDestroy() {
        audio.abandonAudioFocusRequest(focus)
        fileCallback?.onReceiveValue(null)
        fileCallback = null
        root.removeView(web)
        web.destroy()
        super.onDestroy()
    }

    /** Sert les fichiers de assets/ sous une adresse https, nécessaire au micro et à l'AudioWorklet. */
    private inner class Pages : WebViewClient() {
        override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse {
            val url = request.url
            val path = url.path.orEmpty().trimStart('/')
            if (url.scheme == "https" && url.host == HOST && path.isNotEmpty() && !path.contains("..")) {
                try {
                    return WebResourceResponse(mime(path), "utf-8", assets.open(path))
                } catch (_: IOException) {
                    // fichier absent : 404 ci-dessous
                }
            }
            return WebResourceResponse("text/plain", "utf-8", 404, "Not Found", emptyMap(), ByteArrayInputStream(ByteArray(0)))
        }

        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean =
            request.url.host != HOST

        override fun onRenderProcessGone(view: WebView, detail: RenderProcessGoneDetail): Boolean {
            // Le moteur de la page est tombé (mémoire pleine) : on repart, les réglages sont sauvés.
            root.removeView(web)
            web.destroy()
            openPage()
            return true
        }
    }

    private inner class Asks : WebChromeClient() {
        override fun onPermissionRequest(request: PermissionRequest) {
            val wantsMic = PermissionRequest.RESOURCE_AUDIO_CAPTURE in request.resources
            if (!wantsMic || request.origin.host != HOST) {
                request.deny()
            } else if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                request.grant(arrayOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE))
            } else {
                micRequest?.deny()
                micRequest = request
                requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), ASK_MIC)
            }
        }

        override fun onPermissionRequestCanceled(request: PermissionRequest) {
            if (micRequest === request) micRequest = null
        }

        override fun onShowFileChooser(
            view: WebView,
            callback: ValueCallback<Array<Uri>>,
            params: FileChooserParams
        ): Boolean {
            fileCallback?.onReceiveValue(null)
            fileCallback = callback
            val pick = Intent(Intent.ACTION_OPEN_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE)
                .setType("*/*")
                .putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("audio/*", "video/*", "application/ogg"))
            return try {
                startActivityForResult(pick, ASK_SOUND)
                true
            } catch (_: ActivityNotFoundException) {
                fileCallback = null
                toast(R.string.no_picker)
                false
            }
        }
    }

    override fun onRequestPermissionsResult(code: Int, permissions: Array<String>, results: IntArray) {
        super.onRequestPermissionsResult(code, permissions, results)
        if (code != ASK_MIC) return
        val request = micRequest ?: return
        micRequest = null
        if (results.firstOrNull() == PackageManager.PERMISSION_GRANTED) {
            request.grant(arrayOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE))
        } else {
            request.deny()
        }
    }

    @Deprecated("API simple, sans dépendance AndroidX")
    override fun onActivityResult(code: Int, result: Int, data: Intent?) {
        super.onActivityResult(code, result, data)
        val uri = if (result == RESULT_OK) data?.data else null
        when (code) {
            ASK_SOUND -> {
                fileCallback?.onReceiveValue(if (uri == null) null else arrayOf(uri))
                fileCallback = null
            }
            ASK_SAVE -> if (uri == null) js("window.remanence.saved(null)") else copyTake(uri)
        }
    }

    private fun copyTake(uri: Uri) {
        Thread {
            val ok = try {
                contentResolver.openOutputStream(uri, "wt")?.use { out -> takeFile.inputStream().use { it.copyTo(out) } } != null
            } catch (_: Exception) {
                false
            }
            takeFile.delete()
            runOnUiThread {
                if (isDestroyed) return@runOnUiThread
                if (!ok) toast(R.string.save_failed)
                js("window.remanence.saved($ok)")
            }
        }.start()
    }

    private fun toast(text: Int) = Toast.makeText(this, text, Toast.LENGTH_LONG).show()

    /** Appelé depuis la page, sur un fil à part. */
    private inner class Bridge {
        private var out: OutputStream? = null

        @JavascriptInterface
        fun playing(on: Boolean) = runOnUiThread {
            if (on) {
                window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                audio.requestAudioFocus(focus)
            } else {
                window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                audio.abandonAudioFocusRequest(focus)
            }
        }

        @JavascriptInterface
        fun saveBegin(): Boolean = try {
            out?.close()
            out = FileOutputStream(takeFile)
            true
        } catch (_: IOException) {
            false
        }

        @JavascriptInterface
        fun saveChunk(base64: String): Boolean = try {
            val o = out
            o?.write(Base64.decode(base64, Base64.DEFAULT))
            o != null
        } catch (_: IOException) {
            false
        }

        @JavascriptInterface
        fun saveEnd(name: String): Boolean {
            try {
                out?.close()
            } catch (_: IOException) {
                return false
            } finally {
                out = null
            }
            runOnUiThread {
                val save = Intent(Intent.ACTION_CREATE_DOCUMENT)
                    .addCategory(Intent.CATEGORY_OPENABLE)
                    .setType("audio/x-wav")
                    .putExtra(Intent.EXTRA_TITLE, name)
                try {
                    startActivityForResult(save, ASK_SAVE)
                } catch (_: ActivityNotFoundException) {
                    toast(R.string.save_failed)
                    js("window.remanence.saved(false)")
                }
            }
            return true
        }
    }

    private companion object {
        const val HOST = "appassets.androidplatform.net" // domaine réservé par Google à cet usage, jamais joint
        const val HOME = "https://$HOST/index.html"
        const val ASK_MIC = 1
        const val ASK_SOUND = 2
        const val ASK_SAVE = 3

        fun mime(path: String) = when (path.substringAfterLast('.')) {
            "html" -> "text/html"
            "js" -> "text/javascript"
            "css" -> "text/css"
            "svg" -> "image/svg+xml"
            "woff2" -> "font/woff2"
            else -> "application/octet-stream"
        }
    }
}
