<script setup lang="ts">
import { ref, nextTick } from 'vue';
import api from '../api';
import type { Note } from '../api';

const query = ref('');
const messages = ref<{ role: 'user' | 'assistant', content: string, sources?: Note[] }[]>([]);
const loading = ref(false);
const messagesContainer = ref<HTMLElement | null>(null);

const emit = defineEmits<{
  (e: 'select-note', note: Note): void;
}>();

const scrollToBottom = async () => {
  await nextTick();
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight;
  }
};

const sendMessage = async () => {
  if (!query.value.trim()) return;

  const userMsg = query.value;
  messages.value.push({ role: 'user', content: userMsg });
  query.value = '';
  scrollToBottom();
  loading.value = true;

  try {
    const response = await api.chat(userMsg);
    messages.value.push({
      role: 'assistant',
      content: response.data.answer,
      sources: response.data.sources
    });
    scrollToBottom();
  } catch (error) {
    messages.value.push({ role: 'assistant', content: 'Sorry, something went wrong.' });
    scrollToBottom();
  } finally {
    loading.value = false;
  }
};
</script>

<template>
  <div class="flex flex-col h-full bg-white border-l border-gray-200 w-80 shadow-lg">
    <div class="p-4 border-b border-gray-200 bg-gray-50">
      <h3 class="font-bold text-gray-700">Ask your notes</h3>
    </div>

    <div ref="messagesContainer" class="flex-1 overflow-y-auto p-4 space-y-4">
      <div
        v-for="(msg, idx) in messages"
        :key="idx"
        :class="['p-3 rounded-lg text-sm', msg.role === 'user' ? 'bg-blue-100 ml-4' : 'bg-gray-100 mr-4']"
      >
        <p>{{ msg.content }}</p>
        <div v-if="msg.sources && msg.sources.length" class="mt-2 pt-2 border-t border-gray-300">
          <p class="text-xs font-bold text-gray-500 mb-1">Sources:</p>
          <ul class="list-disc pl-3">
            <li
              v-for="source in msg.sources"
              :key="source.id"
              class="text-xs text-blue-600 truncate cursor-pointer hover:underline"
              @click="emit('select-note', source)"
            >
              {{ source.title || 'Untitled' }}
            </li>
          </ul>
        </div>
      </div>
      <div v-if="loading" class="text-center text-gray-400 text-sm">Thinking...</div>
    </div>

    <div class="p-4 border-t border-gray-200">
      <div class="flex">
        <input
          v-model="query"
          @keyup.enter="sendMessage"
          type="text"
          placeholder="Ask a question..."
          class="flex-1 border rounded-l px-3 py-2 focus:outline-none focus:border-blue-500"
        />
        <button
          @click="sendMessage"
          class="bg-blue-500 text-white px-4 py-2 rounded-r hover:bg-blue-600"
          :disabled="loading"
        >
          Send
        </button>
      </div>
    </div>
  </div>
</template>
