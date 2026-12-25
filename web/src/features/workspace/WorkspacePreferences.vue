<script setup lang="ts">
import { useUi } from "../../locales/ui";
import PreferencesLayout from "../settings/PreferencesLayout.vue";
import NetworkProxy from "../settings/NetworkProxy.vue";
import SettingsModels from "../settings/SettingsModels.vue";
import SettingsUser from "../settings/SettingsUser.vue";
import { workspaceSettings } from "../settings/store";

const u = useUi();
</script>

<template>
  <PreferencesLayout :user-label="u('dataManagement')" :connection-count="workspaceSettings.connections.length">
    <template #network><NetworkProxy /></template>
    <template #models><SettingsModels /></template>
    <template #user><SettingsUser /></template>
  </PreferencesLayout>
</template>
