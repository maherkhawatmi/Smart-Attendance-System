#include <WiFi.h>
#include <HTTPClient.h>
#include <SPI.h>
#include <MFRC522.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// --- NETWORK & SERVER SETTINGS ---
#include "config.h"

// --- HARDWARE PIN DEFINITIONS ---
#define RST_PIN     27
#define SS_PIN      5
#define GREEN_LED   26
#define RED_LED     25
#define BUZZER_PIN  32

MFRC522 mfrc522(SS_PIN, RST_PIN);
LiquidCrystal_I2C lcd(0x27, 16, 2);

unsigned long lastScanTime = 0;

void setup() {
  Serial.begin(115200);

  pinMode(GREEN_LED, OUTPUT);
  pinMode(RED_LED, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(GREEN_LED, LOW);
  digitalWrite(RED_LED, LOW);

  SPI.begin(18, 19, 23, 5);
  mfrc522.PCD_Init();

  Wire.begin(21, 22);
  lcd.init();
  lcd.backlight();

  lcd.setCursor(0, 0);
  lcd.print("Connecting Wi-Fi");

  WiFi.begin(WIFI_SSID, WIFI_PASS);
  int attempt = 0;
  while (WiFi.status() != WL_CONNECTED && attempt < 20) {
    delay(500);
    Serial.print(".");
    attempt++;
  }

  lcd.clear();
  if (WiFi.status() == WL_CONNECTED) {
    lcd.setCursor(0, 0);
    lcd.print("Scan your card");
    lcd.setCursor(0, 1);
    lcd.print("Ready to scan");
    beepSuccess();
  } else {
    lcd.setCursor(0, 0);
    lcd.print("Wi-Fi offline");
    lcd.setCursor(0, 1);
    lcd.print("Check hotspot");
    digitalWrite(RED_LED, HIGH);
  }
}

void loop() {
  if (!mfrc522.PICC_IsNewCardPresent() || !mfrc522.PICC_ReadCardSerial()) {
    return;
  }

  if (millis() - lastScanTime < 3000) {
    mfrc522.PICC_HaltA();
    return;
  }
  lastScanTime = millis();

  String cardUID = "";
  for (byte i = 0; i < mfrc522.uid.size; i++) {
    if (mfrc522.uid.uidByte[i] < 0x10) cardUID += "0";
    cardUID += String(mfrc522.uid.uidByte[i], HEX);
    if (i < mfrc522.uid.size - 1) cardUID += " ";
  }
  cardUID.toUpperCase();

  Serial.println("Scanned UID: " + cardUID);
  sendScanData(cardUID);

  mfrc522.PICC_HaltA();
  mfrc522.PCD_StopCrypto1();
}

void sendScanData(String uid) {
  if (WiFi.status() != WL_CONNECTED) {
    showLCD("Wi-Fi lost", "Check hotspot");
    digitalWrite(RED_LED, HIGH);
    beepError();
    digitalWrite(RED_LED, LOW);
  } else {
    HTTPClient http;
    String url = "http://" + String(SERVER_IP) + ":" + String(SERVER_PORT) + "/api/scan";
    http.setTimeout(5000);
    http.begin(url);
    http.addHeader("Content-Type", "application/json");

    String jsonPayload = "{\"card_uid\":\"" + uid + "\"}";
    int httpResponseCode = http.POST(jsonPayload);

    if (httpResponseCode == 200) {
      digitalWrite(GREEN_LED, HIGH);
      showLCD("Attendance saved", uid);
      beepSuccess();
      delay(5000);
      digitalWrite(GREEN_LED, LOW);
    } else {
      digitalWrite(RED_LED, HIGH);
      if (httpResponseCode == 400) {
        showLCD("Session closed", "Start session");
      } else if (httpResponseCode == 409) {
        showLCD("Already marked", uid);
      } else if (httpResponseCode == 403) {
        showLCD("Not enrolled", "in this course");
      } else if (httpResponseCode == 404) {
        showLCD("Unknown card", uid);
      } else if (httpResponseCode < 0) {
        showLCD("Server error", "No connection");
      } else {
        showLCD("HTTP error:", String(httpResponseCode));
      }
      beepError();
      digitalWrite(RED_LED, LOW);
    }
    http.end();
  }

  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("Scan your card");
  lcd.setCursor(0, 1);
  lcd.print("Ready to scan");
}

void showLCD(String line1, String line2) {
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print(line1.substring(0, 16));
  lcd.setCursor(0, 1);
  lcd.print(line2.substring(0, 16));
}

void beepSuccess() {
  digitalWrite(BUZZER_PIN, HIGH);
  delay(200);
  digitalWrite(BUZZER_PIN, LOW);
}

void beepError() {
  digitalWrite(BUZZER_PIN, HIGH);
  delay(3000);
  digitalWrite(BUZZER_PIN, LOW);
  delay(250);
  digitalWrite(BUZZER_PIN, HIGH);
  delay(3000);
  digitalWrite(BUZZER_PIN, LOW);
}
