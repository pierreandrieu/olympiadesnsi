$(document).ready(function () {
    const elementRendus = document.getElementById('rendus-participants');
    if (!elementRendus) {
        return;
    }
    const originalData = JSON.parse(elementRendus.textContent);

    // Fonction pour initialiser DataTables
    function initDataTable() {
        return $('.data-table').DataTable({
            scrollX: true,
            data: transformDataForDataTable(originalData),
            columns: [
                {data: 'username', width: '150px'},
                {data: 'exerciceId', width: '100px'},
                {data: 'exerciceTitre', width: '150px'},
                {data: 'solution', width: '100px'},
                {data: 'expected', width: '100px'}
            ],
            columnDefs: [
                {targets: "_all", className: "dt-head-center"}
            ],
            language: {
                "lengthMenu": "Afficher _MENU_ éléments par page",
                "zeroRecords": "Aucun élément trouvé",
                "info": "Affichage de la page _PAGE_ sur _PAGES_",
                "infoEmpty": "Aucun enregistrement disponible",
                "infoFiltered": "(filtré de _MAX_ enregistrements au total)",
                "search": "Recherche:",
                "paginate": {
                    "first": "Premier",
                    "last": "Dernier",
                    "next": "Suivant",
                    "previous": "Précédent"
                }
            }
        });
    }

    function formaterCellule(valeur, largeur) {
        const cellule = document.createElement('div');
        cellule.className = 'scrollable-cell';
        cellule.style.width = largeur;
        cellule.textContent = valeur;
        return cellule.outerHTML;
    }

    function transformDataForDataTable(data) {
        return data.map(rendu => ({
            username: formaterCellule(rendu.username, '100px'),
            exerciceId: formaterCellule(rendu.exerciceId, '100px'),
            exerciceTitre: formaterCellule(rendu.exerciceTitre, '100px'),
            solution: formaterCellule(rendu.solution, '200px'),
            expected: formaterCellule(rendu.expected, '200px')
        }));
    }

    let table = initDataTable();

    function filterData() {
        const exerciceId = $('#exercice-select').val();
        const participantId = $('#participant-select').val();

        const filteredData = originalData.filter(item => {
            const matchesExercice = exerciceId === "all" || item.exerciceId.toString() === exerciceId;
            const matchesParticipant = participantId === "all" || item.participantId.toString() === participantId;
            return matchesExercice && matchesParticipant;
        });

        table.clear();
        table.rows.add(transformDataForDataTable(filteredData));
        table.draw();
    }

    $('#exercice-select, #participant-select').change(filterData);
    filterData();
});

$(document).ready(function () {
    $('table.participants-table').DataTable({
        language: {
            lengthMenu: "Afficher _MENU_ éléments par page",
            zeroRecords: "Aucun élément trouvé",
            info: "Affichage de la page _PAGE_ sur _PAGES_",
            infoEmpty: "Aucun enregistrement disponible",
            infoFiltered: "(filtré de _MAX_ enregistrements au total)",
            search: "Recherche:",
            paginate: {
                first: "Premier",
                last: "Dernier",
                next: "Suivant",
                previous: "Précédent"
            },
            aria: {
                sortAscending: ": activer pour trier la colonne par ordre croissant",
                sortDescending: ": activer pour trier la colonne par ordre décroissant"
            }
        }
    });
});
