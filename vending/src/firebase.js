// Import the functions you need from the SDKs you need
import { initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";
import { getFirestore } from "firebase/firestore";
// TODO: Add SDKs for Firebase products that you want to use
// https://firebase.google.com/docs/web/setup#available-libraries

// Your web app's Firebase configuration
const firebaseConfig = {
  apiKey: "AIzaSyAGFX4x375jXl57xmQp4O4uzmH10XPtoys",
  authDomain: "trash2treasure-4c159.firebaseapp.com",
  projectId: "trash2treasure-4c159",
  storageBucket: "trash2treasure-4c159.firebasestorage.app",
  messagingSenderId: "516616555417",
  appId: "1:516616555417:web:2cb85a4d26365caed66108"
};

// Initialize Firebase
const app = initializeApp(firebaseConfig);

export const auth = getAuth(app);
export const db = getFirestore(app);