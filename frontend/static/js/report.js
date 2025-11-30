const { useState, useEffect } = React;

function App() {
  const [users, setUsers] = useState([]);
  const [selectedUser, setSelectedUser] = useState(null);
  const [pets, setPets] = useState([]);
  const [selectedPet, setSelectedPet] = useState(null);
  const [actions, setActions] = useState([]);

  useEffect(() => {
    fetch("/users/")
      .then(res => res.json())
      .then(data => setUsers(data.users))
      .catch(console.error);
  }, []);

  useEffect(() => {
    if (!selectedUser) return;
    fetch(`/pets?user_id=${selectedUser.id}`)
      .then(res => res.json())
      .then(data => setPets(data))
      .catch(console.error);
  }, [selectedUser]);

  useEffect(() => {
    if (!selectedPet) return;
    fetch(`/actions/pet/${selectedPet.id}`)
      .then(res => res.json())
      .then(data => setActions(data))
      .catch(err => setActions([]));
  }, [selectedPet]);

  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-6">Relatório de Pets e Ações</h1>

      <div className="mb-4">
        <label className="block mb-2 font-semibold">Selecione um Usuário:</label>
        <select
          className="border p-2 rounded w-full"
          onChange={e => {
            const user = users.find(u => u.id === Number(e.target.value));
            setSelectedUser(user);
            setSelectedPet(null);
            setActions([]);
          }}
          value={selectedUser?.id || ""}
        >
          <option value="">-- Selecione --</option>
          {users.map(u => <option key={u.id} value={u.id}>{u.name}</option>)}
        </select>
      </div>

      {selectedUser && (
        <div className="mb-4">
          <label className="block mb-2 font-semibold">Selecione um Pet:</label>
          <select
            className="border p-2 rounded w-full"
            onChange={e => {
              const pet = pets.find(p => p.id === Number(e.target.value));
              setSelectedPet(pet);
            }}
            value={selectedPet?.id || ""}
          >
            <option value="">-- Selecione --</option>
            {pets.map(p => <option key={p.id} value={p.id}>{p.name} ({p.species})</option>)}
          </select>
        </div>
      )}

      {selectedPet && (
        <div className="mt-6 bg-white p-4 rounded shadow">
          <h2 className="text-xl font-semibold mb-2">Ações de {selectedPet.name}</h2>
          {actions.length === 0 ? <p>Nenhuma ação registrada.</p> :
            <ul className="list-disc pl-5">
              {actions.map((a, idx) => (
                <li key={idx}>
                  {a.action_type} - Início: {new Date(a.start_time).toLocaleString()} | Fim: {new Date(a.end_time).toLocaleString()}
                </li>
              ))}
            </ul>
          }
        </div>
      )}
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
