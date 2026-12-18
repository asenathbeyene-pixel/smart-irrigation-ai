package com.smartirrigation.app

import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.POST

data class LoginRequest(val username: String, val password: String)
data class UserInfo(val id: Int, val username: String, val role: String, val full_name: String)
data class LoginResponse(val token: String, val user: UserInfo)

data class FieldItem(
    val id: Int,
    val name: String,
    val location: String,
    val size_hectares: Double,
    val soil_type: String,
    val crop: String,
    val growth_stage: String
)
data class FieldsResponse(val fields: List<FieldItem>)

data class SensorRequest(val field_id: Int)
data class SensorResponse(
    val id: Int,
    val field_id: Int,
    val soil_moisture_percent: Double,
    val soil_temperature_c: Double,
    val air_temperature_c: Double,
    val air_humidity_percent: Double,
    val label: String,
    val recorded_at: String
)

data class AIPredictRequest(
    val field_id: Int,
    val soil_moisture: Double,
    val temperature_c: Double,
    val humidity_percent: Double,
    val rainfall_mm: Double = 0.0,
    val forecast_summary: String = "Clear"
)
data class AIPredictResponse(
    val agent_decision: String,
    val ml_prediction: String,
    val ml_confidence: Double,
    val estimated_water_liters: Double,
    val explanation: String
)

data class ScheduleItem(
    val id: Int,
    val field_name: String,
    val recommended_date: String,
    val time_window: String,
    val estimated_water_liters: Double,
    val status: String,
    val reason: String
)
data class SchedulesResponse(val schedules: List<ScheduleItem>)

interface ApiService {
    @POST("api/login")
    suspend fun login(@Body body: LoginRequest): LoginResponse

    @GET("api/fields")
    suspend fun getFields(@Header("Authorization") auth: String): FieldsResponse

    @POST("api/sensors/generate")
    suspend fun generateSensor(
        @Header("Authorization") auth: String,
        @Body body: SensorRequest
    ): SensorResponse

    @POST("api/ai-predict")
    suspend fun runAiPredict(
        @Header("Authorization") auth: String,
        @Body body: AIPredictRequest
    ): AIPredictResponse

    @GET("api/schedules")
    suspend fun getSchedules(@Header("Authorization") auth: String): SchedulesResponse

    companion object {
        fun create(baseUrl: String): ApiService {
            val normalized = if (baseUrl.endsWith("/")) baseUrl else "$baseUrl/"
            return Retrofit.Builder()
                .baseUrl(normalized)
                .addConverterFactory(GsonConverterFactory.create())
                .build()
                .create(ApiService::class.java)
        }
    }
}
