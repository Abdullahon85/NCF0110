<template>
  <footer class="footer">
    <div class="container">
      <div class="footer-content">
        <div v-if="contactInfo?.company_name" class="footer-section">
          <h3>О компании</h3>
          <p>
            {{ contactInfo.company_name }}
            <template v-if="contactInfo.tax_id"><br />ИНН {{ contactInfo.tax_id }}</template>
            <template v-if="contactInfo.legal_address"
              ><br />Юридический адрес: {{ contactInfo.legal_address }}</template
            >
          </p>
        </div>

        <div class="footer-section">
          <h3>Навигация</h3>
          <ul>
            <li><router-link to="/catalog">Каталог</router-link></li>
            <li><router-link to="/news">Новости</router-link></li>
            <li><router-link to="/about">О нас</router-link></li>
            <li><router-link to="/contact">Контакты</router-link></li>
          </ul>
        </div>

        <div v-if="pages.length" class="footer-section">
          <h3>Покупателям</h3>
          <ul>
            <li><router-link to="/promo">Акции</router-link></li>
            <li v-for="p in pages" :key="p.slug">
              <router-link :to="`/info/${p.slug}`">{{ p.title }}</router-link>
            </li>
          </ul>
        </div>

        <div class="footer-section">
          <h3>Контакты</h3>
          <p v-for="line in contactLines" :key="line">{{ line }}</p>
          <div v-if="contactInfo?.working_hours" class="footer-working-hours">
            <span class="footer-hours-label">Обработка заявок:</span>
            <span class="footer-hours-value">{{ contactInfo.working_hours }}</span>
            <span class="footer-hours-tz">(по ташкентскому времени, UTC+5)</span>
          </div>
        </div>
        <div v-if="hasSocial" class="social__media__section">
          <h2 class="social__media">Социальные сети</h2>
          <div class="svg__media">
            <a
              v-if="contactInfo?.instagram"
              :href="contactInfo.instagram"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="Instagram"
            >
              <svg class="svg__fit" viewBox="0 0 24 24" fill="currentColor">
                <path
                  d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163c0-3.403-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44c.795 0 1.439-.645 1.439-1.44s-.644-1.44-1.439-1.44z"
                />
              </svg>
            </a>
            <a
              v-if="contactInfo?.telegram"
              :href="contactInfo.telegram"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="Telegram"
            >
              <svg class="svg__fit" viewBox="0 0 24 24" fill="currentColor">
                <path
                  d="M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z"
                />
              </svg>
            </a>
            <a
              v-if="contactInfo?.whatsapp"
              :href="contactInfo.whatsapp"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="WhatsApp"
            >
              <svg class="svg__fit" viewBox="0 0 24 24" fill="currentColor">
                <path
                  d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 0 1-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 0 1-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 0 1 2.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0 0 12.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 0 0 5.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 0 0-3.48-8.413Z"
                />
              </svg>
            </a>
            <a
              v-if="contactInfo?.facebook"
              :href="contactInfo.facebook"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="Facebook"
            >
              <svg class="svg__fit" viewBox="0 0 24 24" fill="currentColor">
                <path
                  d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"
                />
              </svg>
            </a>
          </div>
        </div>
      </div>

      <div class="footer-bottom">
        <p>&copy; {{ currentYear }} Future Stars. Все права защищены.</p>
      </div>
    </div>
  </footer>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from "vue";
import { contactAPI, pagesAPI } from "@/api";
import type { ContactInfo } from "@/types";
const contactInfo = ref<ContactInfo | null>(null);
// Pages for buyers written in the admin panel; the column is hidden while there are none.
const pages = ref<{ slug: string; title: string }[]>([]);
pagesAPI
  .list()
  .then((r) => (pages.value = r.data))
  .catch(() => (pages.value = []));
// Only what is filled in the admin panel: no empty lines and no empty column.
const contactLines = computed(() => {
  const c = contactInfo.value;
  return c ? [c.phone, c.email, c.address].filter(Boolean) : [];
});
const hasSocial = computed(() => {
  const c = contactInfo.value;
  return Boolean(c?.instagram || c?.telegram || c?.whatsapp || c?.facebook);
});
const currentYear = computed(() => new Date().getFullYear());

onMounted(async () => {
  try {
    const response = await contactAPI.getInfo();
    contactInfo.value = response.data;
  } catch (error) {
    console.error("Failed to load contact info:", error);
  }
});
</script>

<!-- Styles in styles/site/ -->
