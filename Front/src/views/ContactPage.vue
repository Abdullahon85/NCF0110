<template>
  <div class="contact-page">
    <div class="container">
      <h1>Контакты</h1>

      <div class="contact-layout">
        <div class="contact-info-section">
          <h2>Свяжитесь с нами</h2>

          <div v-if="loadingInfo" class="loading-container">
            <div class="loading-spinner"></div>
          </div>

          <div v-else-if="error" class="error-container">
            <p>{{ error }}</p>
            <button class="btn-retry" @click="loadContactInfo">Попробовать снова</button>
          </div>

          <div v-else-if="contactInfo" class="contact-details">
            <div v-if="contactInfo.phone" class="contact-item">
              <span class="icon" aria-hidden="true">
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path
                    d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3 19.5 19.5 0 0 1-6-6 19.8 19.8 0 0 1-3.1-8.7A2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"
                  />
                </svg>
              </span>
              <div>
                <strong>Телефон:</strong>
                <p>{{ contactInfo.phone }}</p>
              </div>
            </div>

            <div v-if="contactInfo.email" class="contact-item">
              <span class="icon" aria-hidden="true">
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <rect x="2" y="4" width="20" height="16" rx="2" />
                  <path d="m22 7-10 6L2 7" />
                </svg>
              </span>
              <div>
                <strong>Email:</strong>
                <p>{{ contactInfo.email }}</p>
              </div>
            </div>

            <div v-if="contactInfo.address" class="contact-item">
              <span class="icon" aria-hidden="true">
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0z" />
                  <circle cx="12" cy="10" r="3" />
                </svg>
              </span>
              <div>
                <strong>Адрес:</strong>
                <p>{{ contactInfo.address }}</p>
              </div>
            </div>

            <div v-if="contactInfo.map_url" class="map-container">
              <a
                :href="contactInfo.map_url"
                target="_blank"
                rel="noopener noreferrer"
                class="map-link"
              >
                Открыть на карте →
              </a>
            </div>
          </div>
        </div>

        <div class="contact-form-section">
          <h2>Напишите нам</h2>
          <p>Заполните форму ниже, и мы свяжемся с вами в ближайшее время</p>
          <ContactFormComponent />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue";
import { contactAPI } from "@/api";
import ContactFormComponent from "@/components/ContactFormComponent.vue";
import type { ContactInfo } from "@/types";

const contactInfo = ref<ContactInfo | null>(null);
const loadingInfo = ref(true);
const error = ref<string | null>(null);

const loadContactInfo = async () => {
  loadingInfo.value = true;
  error.value = null;

  try {
    const response = await contactAPI.getInfo();
    contactInfo.value = response.data;
  } catch (err) {
    console.error("Failed to load contact info:", err);
    error.value =
      "Произошла ошибка при загрузке контактной информации. Пожалуйста, попробуйте позже.";
  } finally {
    loadingInfo.value = false;
  }
};

onMounted(() => {
  loadContactInfo();
});
</script>

<style scoped src="@/styles/views/ContactPage.css"></style>
