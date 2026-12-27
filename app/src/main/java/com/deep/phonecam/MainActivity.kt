package com.deep.phonecam

import android.Manifest
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.Matrix
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.view.Gravity
import android.os.Bundle
import android.view.WindowManager
import android.widget.*
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.*
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import java.io.ByteArrayOutputStream
import java.net.*
import java.security.SecureRandom
import java.util.concurrent.Executors
import kotlin.concurrent.thread

class MainActivity : ComponentActivity() {
    @Volatile private var frame: ByteArray? = null
    private var server: ServerSocket? = null
    private var front = false
    private var camera: Camera? = null
    private var photo: ImageCapture? = null
    private var torch = false
    private lateinit var torchButton: Button
    private lateinit var zoom: SeekBar
    @Volatile private var pin = ""
    private var beacon: DatagramSocket? = null
    private val camThread = Executors.newSingleThreadExecutor()
    private lateinit var preview: PreviewView
    private lateinit var info: TextView

    private val ask = registerForActivityResult(ActivityResultContracts.RequestPermission()) {
        if (it) startCamera() else info.text = "Camera permission is needed"
    }

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        pin = getPreferences(MODE_PRIVATE).getString("pin", null) ?: newPin()
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
        fun rounded(color: Long) = GradientDrawable().apply { setColor(color.toInt()); cornerRadius = dp(20).toFloat() }
        info = TextView(this).apply {
            textSize = 18f; setTextColor(Color.WHITE); gravity = Gravity.CENTER
            setLineSpacing(0f, 1.3f)
        }
        preview = PreviewView(this)
        val flip = Button(this).apply {
            text = "Switch camera"; isAllCaps = false; setTextColor(Color.WHITE)
            background = rounded(0xFF2563EB)
            setOnClickListener { front = !front; startCamera() }
        }
        torchButton = Button(this).apply {
            text = "Flash: Off"; isAllCaps = false; setTextColor(Color.WHITE)
            background = rounded(0xFF374151)
            setOnClickListener {
                val c = camera ?: return@setOnClickListener
                if (!c.cameraInfo.hasFlashUnit()) {
                    Toast.makeText(context, "No flash on this camera", Toast.LENGTH_SHORT).show()
                } else {
                    torch = !torch
                    c.cameraControl.enableTorch(torch)
                    text = if (torch) "Flash: On" else "Flash: Off"
                }
            }
        }
        zoom = SeekBar(this).apply {
            max = 100
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(bar: SeekBar, value: Int, fromUser: Boolean) {
                    camera?.cameraControl?.setLinearZoom(value / 100f)
                }
                override fun onStartTrackingTouch(bar: SeekBar) {}
                override fun onStopTrackingTouch(bar: SeekBar) {}
            })
        }
        preview.setOnTouchListener { _, e ->
            if (e.action == android.view.MotionEvent.ACTION_UP) {
                val point = preview.meteringPointFactory.createPoint(e.x, e.y)
                camera?.cameraControl?.startFocusAndMetering(FocusMeteringAction.Builder(point).build())
            }
            true
        }
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(20), dp(20), dp(20))
            background = rounded(0xCC111827)
            addView(info, LinearLayout.LayoutParams(-1, -2))
            addView(TextView(context).apply { text = "Zoom"; setTextColor(Color.LTGRAY) },
                LinearLayout.LayoutParams(-2, -2).apply { topMargin = dp(12) })
            addView(zoom, LinearLayout.LayoutParams(-1, dp(40)))
            addView(LinearLayout(context).apply {
                addView(torchButton, LinearLayout.LayoutParams(0, dp(52), 1f).apply { marginEnd = dp(8) })
                addView(flip, LinearLayout.LayoutParams(0, dp(52), 1f))
            }, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(8) })
        }
        card.addView(Button(this).apply {
            text = "Reset PIN"; isAllCaps = false; setTextColor(Color.WHITE)
            background = rounded(0xFF374151)
            setOnClickListener { pin = newPin(); showAddress() }
        }, LinearLayout.LayoutParams(-1, dp(44)).apply { topMargin = dp(8) })
        setContentView(FrameLayout(this).apply {
            setBackgroundColor(Color.BLACK)
            fitsSystemWindows = true
            addView(preview, FrameLayout.LayoutParams(-1, -1))
            addView(card, FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM).apply { setMargins(dp(16), dp(16), dp(16), dp(16)) })
        })
        startServer()
        startDiscovery()
        if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) startCamera()
        else ask.launch(Manifest.permission.CAMERA)
    }

    override fun onResume() {
        super.onResume()
        showAddress()
    }

    private fun newPin(): String {
        val p = (100000 + SecureRandom().nextInt(900000)).toString()
        getPreferences(MODE_PRIVATE).edit().putString("pin", p).apply()
        return p
    }

    private fun startDiscovery() = thread {
        try {
            val s = DatagramSocket(8765)
            beacon = s
            val packet = DatagramPacket(ByteArray(64), 64)
            while (true) {
                packet.length = 64
                s.receive(packet)
                if (String(packet.data, 0, packet.length) == "PHONECAM?") {
                    val reply = "PHONECAM!".toByteArray()
                    s.send(DatagramPacket(reply, reply.size, packet.socketAddress))
                }
            }
        } catch (_: Exception) { }
    }

    private fun showAddress() {
        val ip = NetworkInterface.getNetworkInterfaces().toList()
            .sortedByDescending { it.name.startsWith("wlan") }
            .flatMap { it.inetAddresses.toList() }
            .firstOrNull { it is Inet4Address && it.isSiteLocalAddress }?.hostAddress
        info.text = if (ip == null) "Connect to Wi-Fi, then reopen the app"
            else "On your PC open:\nhttp://$ip:8080\nPIN: $pin"
    }

    override fun onConfigurationChanged(c: android.content.res.Configuration) {
        super.onConfigurationChanged(c)
        startCamera()
    }

    private fun startCamera() {
        val future = ProcessCameraProvider.getInstance(this)
        future.addListener({
            val provider = future.get()
            val view = Preview.Builder().build().also { it.setSurfaceProvider(preview.surfaceProvider) }
            val analysis = ImageAnalysis.Builder()
                .setTargetResolution(if (resources.configuration.orientation == 2) android.util.Size(1280, 720) else android.util.Size(720, 1280))
                .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                .build()
            analysis.setAnalyzer(camThread) { image ->
                image.use {
                    val m = Matrix().apply { postRotate(it.imageInfo.rotationDegrees.toFloat()) }
                    val raw = it.toBitmap()
                    val bmp = Bitmap.createBitmap(raw, 0, 0, raw.width, raw.height, m, true)
                    val out = ByteArrayOutputStream()
                    bmp.compress(Bitmap.CompressFormat.JPEG, 70, out)
                    frame = out.toByteArray()
                }
            }
            provider.unbindAll()
            val selector = if (front) CameraSelector.DEFAULT_FRONT_CAMERA else CameraSelector.DEFAULT_BACK_CAMERA
            val still = ImageCapture.Builder().build()
            camera = try {
                provider.bindToLifecycle(this, selector, view, analysis, still).also { photo = still }
            } catch (e: IllegalArgumentException) {
                photo = null
                provider.bindToLifecycle(this, selector, view, analysis)
            }
            torch = false
            torchButton.text = "Flash: Off"
            zoom.progress = 0
        }, mainExecutor())
    }

    private fun mainExecutor() = androidx.core.content.ContextCompat.getMainExecutor(this)

    private fun startServer() = thread {
        try {
            val s = ServerSocket(8080)
            server = s
            while (true) { val c = s.accept(); thread { serve(c) } }
        } catch (_: Exception) { }
    }

    private fun takePhoto(): ByteArray? {
        var result: ByteArray? = null
        val done = java.util.concurrent.CountDownLatch(1)
        runOnUiThread {
            val still = photo
            if (still == null) done.countDown()
            else still.takePicture(camThread, object : ImageCapture.OnImageCapturedCallback() {
                override fun onCaptureSuccess(image: ImageProxy) {
                    image.use {
                        val buffer = it.planes[0].buffer
                        result = ByteArray(buffer.remaining()).also { bytes -> buffer.get(bytes) }
                    }
                    done.countDown()
                }
                override fun onError(e: ImageCaptureException) { done.countDown() }
            })
        }
        done.await(8, java.util.concurrent.TimeUnit.SECONDS)
        return result
    }

    private fun serve(client: Socket) {
        try {
            client.use { c ->
                c.soTimeout = 5000
                val path = c.getInputStream().bufferedReader().readLine()?.split(" ")?.getOrNull(1) ?: return
                val out = c.getOutputStream()
                fun send(s: String) = out.write(s.toByteArray())
                fun page(body: String) = send("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nConnection: close\r\n\r\n$body")
                val ok = path.substringAfter("pin=", "") == pin
                if (path.startsWith("/photo") && ok) {
                    val jpg = takePhoto()
                    if (jpg == null) send("HTTP/1.1 503 Unavailable\r\nConnection: close\r\n\r\n")
                    else {
                        send("HTTP/1.1 200 OK\r\nContent-Type: image/jpeg\r\nContent-Length: ${jpg.size}\r\nConnection: close\r\n\r\n")
                        out.write(jpg)
                    }
                } else if (path.startsWith("/video") && ok) {
                    send("HTTP/1.1 200 OK\r\nContent-Type: multipart/x-mixed-replace; boundary=f\r\n\r\n")
                    var last: ByteArray? = null
                    while (!isDestroyed && path.substringAfter("pin=", "") == pin) {
                        val f = frame
                        if (f != null && f !== last) {
                            send("--f\r\nContent-Type: image/jpeg\r\nContent-Length: ${f.size}\r\n\r\n")
                            out.write(f); send("\r\n"); out.flush(); last = f
                        }
                        Thread.sleep(30)
                    }
                } else if (ok) {
                    page("<body style='margin:0;background:#000'><img src='/video?pin=$pin' style='width:100vw;height:100vh;object-fit:contain'>")
                } else {
                    if (path.contains("pin=")) synchronized(this) { Thread.sleep(1000) }
                    page("<form>PIN: <input name='pin' autofocus><button>View</button></form>")
                }
            }
        } catch (_: Exception) { }
    }

    override fun onDestroy() {
        server?.close()
        beacon?.close()
        camThread.shutdown()
        super.onDestroy()
    }
}
