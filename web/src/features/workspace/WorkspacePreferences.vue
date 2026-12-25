<script setup lang="ts">
import PreferencesLayout from "../settings/PreferencesLayout.vue";
import NetworkProxy from "../settings/NetworkProxy.vue";
import SettingsModels from "../settings/SettingsModels.vue";
import SettingsUser from "../settings/SettingsUser.vue";
import { workspaceSettings } from "../settings/store";
</script>

<template>
  <PreferencesLayout :connection-count="workspaceSettings.connections.length">
    <template #general><NetworkProxy /><SettingsUser /></template>
    <template #models><SettingsModels /></template>
  </PreferencesLayout>
</template>
