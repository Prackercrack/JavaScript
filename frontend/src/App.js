import React, { useState, useEffect, createContext, useContext } from 'react';
import './App.css';
import axios from 'axios';
import { User, Heart, Activity, MapPin, FileText, AlertTriangle, Plus, Save, Eye } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Context para manejar el estado global de la evaluación
const EvaluacionContext = createContext();

const useEvaluacion = () => {
  const context = useContext(EvaluacionContext);
  if (!context) {
    throw new Error('useEvaluacion debe ser usado dentro de EvaluacionProvider');
  }
  return context;
};

// Componente Card reutilizable
const Card = ({ children, className = "", onClick = null }) => (
  <div 
    className={`bg-white rounded-lg shadow-md p-6 ${onClick ? 'cursor-pointer hover:shadow-lg transition-shadow' : ''} ${className}`}
    onClick={onClick}
  >
    {children}
  </div>
);

// Dashboard principal
const Dashboard = () => {
  const { evaluacionActual, setVistaActual, crearNuevaEvaluacion } = useEvaluacion();

  const modulos = [
    {
      id: 'datos-paciente',
      titulo: 'Datos del Paciente',
      descripcion: 'Nombre, sexo, edad',
      icon: User,
      color: 'bg-blue-500',
      completado: !!evaluacionActual?.datos_paciente
    },
    {
      id: 'signos-vitales',
      titulo: 'Signos Vitales',
      descripcion: 'Presión, saturación, glucosa',
      icon: Heart,
      color: 'bg-red-500',
      completado: evaluacionActual?.signos_vitales?.length > 0
    },
    {
      id: 'mapa-corporal',
      titulo: 'Mapa Corporal',
      descripcion: 'Lesiones y traumatismos',
      icon: Activity,
      color: 'bg-green-500',
      completado: evaluacionActual?.lesiones?.length > 0
    },
    {
      id: 'estado-clinico',
      titulo: 'Estado Clínico',
      descripcion: 'Consciencia, dolencias',
      icon: AlertTriangle,
      color: 'bg-yellow-500',
      completado: !!evaluacionActual?.estado_clinico
    },
    {
      id: 'historial-medico',
      titulo: 'Historial Médico',
      descripcion: 'Medicamentos, alergias',
      icon: FileText,
      color: 'bg-purple-500',
      completado: !!evaluacionActual?.historial_medico
    },
    {
      id: 'resumen',
      titulo: 'Resumen Final',
      descripcion: 'Reporte completo',
      icon: Eye,
      color: 'bg-gray-500',
      completado: false
    }
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-red-50 p-4">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">🚑 Primera Intervención</h1>
          <p className="text-gray-600">Sistema de Evaluación Médica de Emergencia</p>
          
          {!evaluacionActual && (
            <button
              onClick={crearNuevaEvaluacion}
              className="mt-4 bg-red-600 text-white px-6 py-3 rounded-lg font-semibold flex items-center gap-2 mx-auto hover:bg-red-700 transition-colors"
            >
              <Plus size={20} />
              Nueva Evaluación
            </button>
          )}
        </div>

        {/* Información de evaluación actual */}
        {evaluacionActual && (
          <Card className="mb-6 bg-red-50 border-l-4 border-red-500">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="font-semibold text-gray-800">Evaluación Activa</h3>
                <p className="text-sm text-gray-600">
                  {evaluacionActual.datos_paciente?.nombre || 'Paciente sin identificar'} - 
                  Creada: {new Date(evaluacionActual.fecha_creacion).toLocaleTimeString()}
                </p>
              </div>
              <button
                onClick={crearNuevaEvaluacion}
                className="bg-red-600 text-white px-4 py-2 rounded font-medium hover:bg-red-700 transition-colors"
              >
                Nueva Evaluación
              </button>
            </div>
          </Card>
        )}

        {/* Grid de módulos */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {modulos.map((modulo) => {
            const IconComponent = modulo.icon;
            return (
              <Card
                key={modulo.id}
                onClick={() => evaluacionActual && setVistaActual(modulo.id)}
                className={`relative overflow-hidden ${!evaluacionActual ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                <div className={`absolute top-0 left-0 w-2 h-full ${modulo.color}`}></div>
                <div className="flex items-start gap-4">
                  <div className={`p-3 rounded-lg ${modulo.color} text-white`}>
                    <IconComponent size={24} />
                  </div>
                  <div className="flex-1">
                    <h3 className="font-semibold text-gray-800 mb-1">{modulo.titulo}</h3>
                    <p className="text-sm text-gray-600 mb-2">{modulo.descripcion}</p>
                    {modulo.completado && (
                      <span className="inline-block bg-green-100 text-green-800 text-xs px-2 py-1 rounded">
                        ✓ Completado
                      </span>
                    )}
                  </div>
                </div>
              </Card>
            );
          })}
        </div>

        {/* Instrucciones */}
        {!evaluacionActual && (
          <Card className="mt-8 text-center">
            <h3 className="text-lg font-semibold text-gray-800 mb-2">¿Cómo usar el sistema?</h3>
            <p className="text-gray-600 mb-4">
              1. Haz clic en "Nueva Evaluación" para comenzar<br/>
              2. Utiliza cualquier módulo en el orden que necesites<br/>
              3. Los datos se guardan automáticamente<br/>
              4. Revisa el resumen final antes de transferir al centro de salud
            </p>
          </Card>
        )}
      </div>
    </div>
  );
};

// Componente para datos del paciente
const DatosPaciente = () => {
  const { evaluacionActual, actualizarEvaluacion, setVistaActual } = useEvaluacion();
  const [datos, setDatos] = useState({
    nombre: '',
    sexo: 'masculino',
    edad: ''
  });

  useEffect(() => {
    if (evaluacionActual?.datos_paciente) {
      setDatos(evaluacionActual.datos_paciente);
    }
  }, [evaluacionActual]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await axios.put(`${API}/evaluaciones/${evaluacionActual.id}/datos-paciente`, {
        ...datos,
        edad: parseInt(datos.edad)
      });
      await actualizarEvaluacion();
      alert('Datos del paciente guardados correctamente');
    } catch (error) {
      console.error('Error al guardar datos:', error);
      alert('Error al guardar los datos');
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 p-4">
      <div className="max-w-2xl mx-auto">
        <button
          onClick={() => setVistaActual('dashboard')}
          className="mb-4 text-red-600 hover:text-red-800 font-medium"
        >
          ← Volver al Dashboard
        </button>

        <Card>
          <div className="flex items-center gap-3 mb-6">
            <div className="p-3 bg-blue-500 text-white rounded-lg">
              <User size={24} />
            </div>
            <div>
              <h2 className="text-2xl font-bold text-gray-800">Datos del Paciente</h2>
              <p className="text-gray-600">Información básica de identificación</p>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Nombre completo *
              </label>
              <input
                type="text"
                value={datos.nombre}
                onChange={(e) => setDatos({...datos, nombre: e.target.value})}
                className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="Ingrese el nombre del paciente"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Sexo *
              </label>
              <div className="grid grid-cols-2 gap-4">
                <label className="flex items-center p-3 border border-gray-300 rounded-lg cursor-pointer hover:bg-gray-50">
                  <input
                    type="radio"
                    name="sexo"
                    value="masculino"
                    checked={datos.sexo === 'masculino'}
                    onChange={(e) => setDatos({...datos, sexo: e.target.value})}
                    className="mr-3"
                  />
                  <span className="font-medium">Masculino</span>
                </label>
                <label className="flex items-center p-3 border border-gray-300 rounded-lg cursor-pointer hover:bg-gray-50">
                  <input
                    type="radio"
                    name="sexo"
                    value="femenino"
                    checked={datos.sexo === 'femenino'}
                    onChange={(e) => setDatos({...datos, sexo: e.target.value})}
                    className="mr-3"
                  />
                  <span className="font-medium">Femenino</span>
                </label>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Edad *
              </label>
              <input
                type="number"
                min="0"
                max="120"
                value={datos.edad}
                onChange={(e) => setDatos({...datos, edad: e.target.value})}
                className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="Edad en años"
                required
              />
            </div>

            <button
              type="submit"
              className="w-full bg-blue-600 text-white py-3 px-6 rounded-lg font-semibold hover:bg-blue-700 transition-colors flex items-center justify-center gap-2"
            >
              <Save size={20} />
              Guardar Datos del Paciente
            </button>
          </form>
        </Card>
      </div>
    </div>
  );
};

// Componente principal con provider
function App() {
  const [evaluacionActual, setEvaluacionActual] = useState(null);
  const [vistaActual, setVistaActual] = useState('dashboard');

  const crearNuevaEvaluacion = async () => {
    try {
      const response = await axios.post(`${API}/evaluaciones`, {
        bombero_responsable: "Sistema", // Puedes modificar esto
        ubicacion_incidente: ""
      });
      setEvaluacionActual(response.data);
      setVistaActual('dashboard');
    } catch (error) {
      console.error('Error al crear evaluación:', error);
      alert('Error al crear nueva evaluación');
    }
  };

  const actualizarEvaluacion = async () => {
    if (!evaluacionActual) return;
    try {
      const response = await axios.get(`${API}/evaluaciones/${evaluacionActual.id}`);
      setEvaluacionActual(response.data);
    } catch (error) {
      console.error('Error al actualizar evaluación:', error);
    }
  };

  const contextValue = {
    evaluacionActual,
    setEvaluacionActual,
    vistaActual,
    setVistaActual,
    crearNuevaEvaluacion,
    actualizarEvaluacion
  };

  const renderVista = () => {
    switch (vistaActual) {
      case 'datos-paciente':
        return <DatosPaciente />;
      default:
        return <Dashboard />;
    }
  };

  return (
    <EvaluacionContext.Provider value={contextValue}>
      <div className="App">
        {renderVista()}
      </div>
    </EvaluacionContext.Provider>
  );
}

export default App;