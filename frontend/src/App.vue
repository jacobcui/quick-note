<script setup lang="ts">
import { ref } from 'vue';
import NotebookList from './components/NotebookList.vue';
import NoteEditor from './components/NoteEditor.vue';
import ChatInterface from './components/ChatInterface.vue';
import api from './api';
import type { Note, Notebook, NoteSummary } from './api';

const selectedNote = ref<Note | null>(null);
const selectedNotebook = ref<Notebook | null>(null);
const showChat = ref(false);
const searchQuery = ref('');
const searchResults = ref<Note[]>([]);
const selectedSearchIndex = ref(-1);
const searchResultsContainer = ref<HTMLElement | null>(null);

const handleSelectNotebook = (nb: Notebook) => {
  selectedNotebook.value = nb;
  selectedNote.value = null; // Prepare for new note
};

const handleSelectNote = async (noteSummary: NoteSummary | Note) => {
  // If it's a search result, it's already a full Note
  if ('content' in noteSummary && noteSummary.content && noteSummary.content.length > 200 && !noteSummary.content.endsWith('...')) {
      selectedNote.value = noteSummary as Note;
  } else {
      // Fetch full note details
      try {
        const res = await api.getNote(noteSummary.id);
        selectedNote.value = res.data;
      } catch (e) {
          console.error("Failed to fetch note details", e);
          alert("Failed to load note.");
          return;
      }
  }
  selectedNotebook.value = null;
};

const handleNoteUpdated = async () => {
  // Refresh lists if needed
  // In a real app we'd use a store (Pinia)
  // Here we can trigger a refresh on NotebookList via ref or key
  notebookListKey.value++;
};

const notebookListKey = ref(0);

const performSearch = async () => {
  if (!searchQuery.value) {
    searchResults.value = [];
    selectedSearchIndex.value = -1;
    return;
  }
  const res = await api.search(searchQuery.value);
  searchResults.value = res.data;
  selectedSearchIndex.value = -1; // Reset selection on new search
};

const handleSearchKeydown = (e: KeyboardEvent) => {
  if (searchResults.value.length === 0) return;

  if (e.key === 'ArrowDown') {
    e.preventDefault();
    if (selectedSearchIndex.value < searchResults.value.length - 1) {
      selectedSearchIndex.value++;
      scrollToSelected();
    }
  } else if (e.key === 'ArrowUp') {
    e.preventDefault();
    if (selectedSearchIndex.value > 0) {
      selectedSearchIndex.value--;
      scrollToSelected();
    }
  } else if (e.key === 'Enter') {
    e.preventDefault();
    if (selectedSearchIndex.value >= 0 && selectedSearchIndex.value < searchResults.value.length) {
      handleSelectNote(searchResults.value[selectedSearchIndex.value]);
      searchResults.value = [];
      searchQuery.value = ''; // Optional: clear query after selection
    }
  } else if (e.key === 'Escape') {
    searchResults.value = [];
    selectedSearchIndex.value = -1;
  }
};

const scrollToSelected = () => {
  if (!searchResultsContainer.value) return;
  // Index 0 is the header "Results/Close", so items start from index 1.
  const items = searchResultsContainer.value.children;
  if (selectedSearchIndex.value >= 0 && selectedSearchIndex.value + 1 < items.length) {
    const item = items[selectedSearchIndex.value + 1] as HTMLElement;
    item.scrollIntoView({ block: 'nearest' });
  }
};

const stripHtml = (html: string) => {
  return html ? html.replace(/<[^>]*>?/gm, '') : '';
};
</script>

<template>
  <div class="flex h-screen w-screen overflow-hidden text-gray-800">
    <!-- Sidebar -->
    <NotebookList
      :key="notebookListKey"
      :selected-note="selectedNote"
      @select-notebook="handleSelectNotebook"
      @select-note="handleSelectNote"
    />

    <!-- Main Content -->
    <div class="flex-1 flex flex-col relative">
      <!-- Top Bar -->
      <div class="h-12 border-b border-gray-200 flex items-center px-4 justify-between bg-white">
        <div class="flex items-center space-x-4 w-1/2">
          <span class="font-bold text-lg">Quick Note</span>
          <div class="relative flex-1">
             <input
              v-model="searchQuery"
              @input="performSearch"
              @keydown="handleSearchKeydown"
              type="text"
              placeholder="Search notes semantically..."
              class="border rounded px-2 py-1 text-sm w-full"
            />
            <div v-if="searchResults.length > 0 && searchQuery" ref="searchResultsContainer" class="absolute top-full left-0 w-full bg-white border shadow-lg z-10 max-h-64 overflow-y-auto">
               <div class="p-2 border-b bg-gray-50 flex justify-between">
                 <span class="text-xs font-bold">Results</span>
                 <button @click="searchResults = []" class="text-xs text-red-500">Close</button>
               </div>
               <div
              v-for="(res, index) in searchResults"
              :key="res.id"
              class="p-2 cursor-pointer text-sm"
              :class="{ 'bg-blue-100': index === selectedSearchIndex, 'hover:bg-gray-100': index !== selectedSearchIndex }"
              @click="handleSelectNote(res); searchResults = []"
            >
              {{ res.title || 'Untitled' }}
              <div class="text-xs text-gray-500 truncate">{{ stripHtml(res.content) }}</div>
            </div>
            </div>
          </div>
        </div>
        <div>
          <button
            @click="showChat = !showChat"
            class="px-3 py-1 bg-purple-600 text-white rounded text-sm hover:bg-purple-700"
          >
            {{ showChat ? 'Hide Chat' : 'Ask AI' }}
          </button>
        </div>
      </div>

      <!-- Editor -->
      <div class="flex-1 flex flex-col h-full overflow-hidden relative">
        <div v-if="selectedNote || selectedNotebook" class="h-full">
          <NoteEditor
            :note="selectedNote"
            :notebook="selectedNotebook"
            @note-updated="handleNoteUpdated"
          />
        </div>
        <div v-else class="flex-1 flex items-center justify-center text-gray-400">
          Select a notebook or note to start.
        </div>
      </div>
    </div>

    <!-- Chat Sidebar -->
    <div v-if="showChat" class="w-80 h-full border-l border-gray-200 z-20">
      <ChatInterface @select-note="handleSelectNote" />
    </div>
  </div>
</template>

<style>
/* ... existing styles ... */
</style>
