<script setup lang="ts">
// shadcn Dialog on a native <dialog>: focus trap, Esc and focus return come free.
import { onBeforeUnmount, onMounted, ref } from "vue";
import Icon from "./Icon.vue";
import { useUi } from "../locales/ui";

const props = withDefaults(
  defineProps<{ title: string; description?: string; busy?: boolean; size?: "lg"; closeOnBackdrop?: boolean }>(),
  { closeOnBackdrop: true },
);
const emit = defineEmits<{ close: [] }>();
const dialog = ref<HTMLDialogElement>();
const u = useUi();
let trigger: HTMLElement | null = null;
let pressedOutside = false;

onMounted(() => {
  trigger = document.activeElement as HTMLElement;
  dialog.value?.showModal();
});
onBeforeUnmount(() => {
  dialog.value?.close();
  if (trigger?.isConnected) trigger.focus();
});

function isOutside(event: MouseEvent, el: HTMLElement): boolean {
  // Synthetic keyboard clicks report (0, 0) with detail === 0 and must never count as backdrop clicks.
  if (event.detail === 0) return false;
  const rect = el.getBoundingClientRect();
  return (
    event.clientX < rect.left ||
    event.clientX > rect.right ||
    event.clientY < rect.top ||
    event.clientY > rect.bottom
  );
}
function onPointerDown(event: PointerEvent) {
  pressedOutside = Boolean(dialog.value && event.target === dialog.value && isOutside(event, dialog.value));
}
function onBackdropClick(event: MouseEvent) {
  const shouldClose =
    !props.busy &&
    props.closeOnBackdrop &&
    pressedOutside &&
    Boolean(dialog.value && event.target === dialog.value && isOutside(event, dialog.value)) &&
    !globalThis.getSelection?.()?.toString();
  pressedOutside = false;
  if (shouldClose) emit("close");
}
</script>

<template>
  <dialog
    ref="dialog"
    class="dlg"
    :class="size"
    :aria-label="title"
    @cancel.prevent="!busy && emit('close')"
    @pointerdown="onPointerDown"
    @click="onBackdropClick"
  >
    <div class="dlg-body">
      <div class="dlg-head">
        <h2 class="dlg-title">{{ title }}</h2>
        <p v-if="description" class="dlg-desc">{{ description }}</p>
      </div>
      <slot />
      <div v-if="$slots.footer" class="dlg-foot"><slot name="footer" /></div>
    </div>
    <button class="btn btn-ghost btn-icon btn-xs dlg-close" type="button" :aria-label="u('close')" :disabled="busy" @click="emit('close')"><Icon name="x" /></button>
  </dialog>
</template>
