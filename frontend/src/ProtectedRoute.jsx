import { Navigate, useLocation } from 'react-router-dom';
import { getToken } from './api';
import { useUser } from './UserContext';
import { useEffect } from 'react';


const ProtectedRoute = ({ children }) => {
  const { currentUser } = useUser();
  const token = getToken();
  const location = useLocation();
  

  const isAuthenticated = () => {

    if (token) {
      return true;
    }
    

    if (currentUser) {
      return true;
    }
    

    return false;
  };
  

  useEffect(() => {
    if (!isAuthenticated()) {
      console.warn(`Unauthorized access attempt to: ${location.pathname}`);
    }
  }, [location.pathname]);
  

  if (!isAuthenticated()) {
    return <Navigate to="/" replace state={{ from: location }} />;
  }
  

  return children;
};

export default ProtectedRoute; 