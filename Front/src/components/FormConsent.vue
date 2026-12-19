<template>
  <div class="form-consent">
    <label class="form-consent__label">
      <input v-model="agreed" type="checkbox" required />
      <span>
        Согласен на обработку персональных данных по
        <router-link to="/info/privacy" target="_blank">Политике конфиденциальности</router-link>
      </span>
    </label>
    <p v-if="publishesName" class="form-consent__note">
      Имя и текст увидят все посетители сайта. Можно указать псевдоним.
    </p>
    <span v-if="error" class="field-error" role="alert">{{ error }}</span>
  </div>
</template>

<script setup lang="ts">
// Consent to personal data processing. The server refuses the form without it
// (back/api/serializers.py PublicFormMixin), so the box must stay empty by default.
const agreed = defineModel<boolean>({ required: true });
defineProps<{ publishesName?: boolean; error?: string }>();
</script>
