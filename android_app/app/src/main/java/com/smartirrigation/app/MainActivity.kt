package com.smartirrigation.app

import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class MainActivity : AppCompatActivity() {

    private var authToken: String? = null
    private var selectedFieldId: Int? = null
    private var lastMoisture: Double = 35.0
    private var lastAirTemp: Double = 26.0
    private var lastHumidity: Double = 50.0

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        val etServerUrl = findViewById<EditText>(R.id.etServerUrl)
        val etUsername = findViewById<EditText>(R.id.etUsername)
        val etPassword = findViewById<EditText>(R.id.etPassword)
        val btnLogin = findViewById<Button>(R.id.btnLogin)
        val btnSimulate = findViewById<Button>(R.id.btnSimulate)
        val btnAiPredict = findViewById<Button>(R.id.btnAiPredict)
        val btnSchedules = findViewById<Button>(R.id.btnSchedules)
        val tvOutput = findViewById<TextView>(R.id.tvOutput)

        btnLogin.setOnClickListener {
            val url = etServerUrl.text.toString().trim()
            val user = etUsername.text.toString().trim()
            val pass = etPassword.text.toString()

            CoroutineScope(Dispatchers.IO).launch {
                try {
                    val api = ApiService.create(url)
                    val loginRes = api.login(LoginRequest(user, pass))
                    authToken = "Bearer ${loginRes.token}"
                    val fieldsRes = api.getFields(authToken!!)
                    selectedFieldId = fieldsRes.fields.firstOrNull()?.id
                    val fieldText = fieldsRes.fields.joinToString("\n") {
                        "- ${it.name} (${it.crop}, ${it.soil_type}, ${it.size_hectares} ha)"
                    }
                    withContext(Dispatchers.Main) {
                        tvOutput.text = "Welcome, ${loginRes.user.full_name}!\n\nFields:\n$fieldText"
                    }
                } catch (e: Exception) {
                    withContext(Dispatchers.Main) {
                        tvOutput.text = "Login error: ${e.message}"
                    }
                }
            }
        }

        btnSimulate.setOnClickListener {
            val token = authToken ?: return@setOnClickListener
            val fid = selectedFieldId ?: return@setOnClickListener
            val url = etServerUrl.text.toString().trim()

            CoroutineScope(Dispatchers.IO).launch {
                try {
                    val res = ApiService.create(url).generateSensor(token, SensorRequest(fid))
                    lastMoisture = res.soil_moisture_percent
                    lastAirTemp = res.air_temperature_c
                    lastHumidity = res.air_humidity_percent
                    withContext(Dispatchers.Main) {
                        tvOutput.text = "${res.label}\n" +
                            "Soil Moisture: ${res.soil_moisture_percent}%\n" +
                            "Soil Temp: ${res.soil_temperature_c}°C\n" +
                            "Air Temp: ${res.air_temperature_c}°C\n" +
                            "Air Humidity: ${res.air_humidity_percent}%\n" +
                            "Time: ${res.recorded_at}"
                    }
                } catch (e: Exception) {
                    withContext(Dispatchers.Main) {
                        tvOutput.text = "Simulation error: ${e.message}"
                    }
                }
            }
        }

        btnAiPredict.setOnClickListener {
            val token = authToken ?: return@setOnClickListener
            val fid = selectedFieldId ?: return@setOnClickListener
            val url = etServerUrl.text.toString().trim()

            CoroutineScope(Dispatchers.IO).launch {
                try {
                    val res = ApiService.create(url).runAiPredict(
                        token,
                        AIPredictRequest(fid, lastMoisture, lastAirTemp, lastHumidity)
                    )
                    withContext(Dispatchers.Main) {
                        tvOutput.text = "AI Decision: ${res.agent_decision}\n" +
                            "ML: ${res.ml_prediction} (${(res.ml_confidence * 100).toInt()}%)\n" +
                            "Est. Water: ${res.estimated_water_liters} L\n\n" +
                            res.explanation
                    }
                } catch (e: Exception) {
                    withContext(Dispatchers.Main) {
                        tvOutput.text = "AI error: ${e.message}"
                    }
                }
            }
        }

        btnSchedules.setOnClickListener {
            val token = authToken ?: return@setOnClickListener
            val url = etServerUrl.text.toString().trim()

            CoroutineScope(Dispatchers.IO).launch {
                try {
                    val res = ApiService.create(url).getSchedules(token)
                    val listText = res.schedules.take(5).joinToString("\n\n") {
                        "${it.field_name} | ${it.recommended_date} (${it.time_window})\n" +
                            "Status: ${it.status} | Water: ${it.estimated_water_liters} L"
                    }
                    withContext(Dispatchers.Main) {
                        tvOutput.text = if (listText.isBlank()) "No schedules yet." else listText
                    }
                } catch (e: Exception) {
                    withContext(Dispatchers.Main) {
                        tvOutput.text = "Schedules error: ${e.message}"
                    }
                }
            }
        }
    }
}
