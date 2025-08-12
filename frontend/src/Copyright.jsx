import React from 'react';
import { useUser } from './UserContext';

export default function Copyright() {
  const { isDarkMode } = useUser();
  
  return (
    <div 
      style={{
        position: 'fixed',
        bottom: '12px',
        right: '12px',
        fontSize: '11px',
        opacity: 0.8,
        fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
        color: isDarkMode ? '#9ca3af' : '#06b6d4',
        zIndex: 9999
      }}
    >
      Copyright © 2025 Code Dance. All Rights Reserved.
    </div>
  );
}