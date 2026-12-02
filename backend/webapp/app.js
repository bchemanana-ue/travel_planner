(function () {
    'use strict';

    const telegram = window.Telegram && window.Telegram.WebApp
        ? window.Telegram.WebApp
        : null;

    // initData передаётся Telegram при каждом запуске Mini App.
    // Параметр в адресе нужен только для отладки в обычном браузере.
    const queryInitData = new URLSearchParams(window.location.search)
        .get('initData') || '';

    const initData = (telegram && telegram.initData) || queryInitData;

    const elements = {
        userName: document.getElementById('user-name'),
        roleBadge: document.getElementById('role-badge'),
        error: document.getElementById('error'),
        authCard: document.getElementById('auth-card'),
        createCard: document.getElementById('create-card'),
        tripsCard: document.getElementById('trips-card'),
        tripsEmpty: document.getElementById('trips-empty'),
        tripsList: document.getElementById('trips'),
        tripForm: document.getElementById('trip-form'),
        submitButton: document.querySelector('#trip-form .button')
    };

    function showError(message) {
        elements.error.textContent = message;
        elements.error.hidden = false;
    }

    function clearError() {
        elements.error.hidden = true;
        elements.error.textContent = '';
    }

    async function api(path, options) {
        const settings = Object.assign({}, options || {});
        const headers = Object.assign(
            { 'Content-Type': 'application/json' },
            settings.headers || {}
        );

        if (initData) {
            headers['X-Telegram-Init-Data'] = initData;
        }

        settings.headers = headers;

        const response = await fetch(path, settings);

        let data = null;

        try {
            data = await response.json();
        } catch (error) {
            data = null;
        }

        if (!response.ok) {
            const detail = data && data.detail;
            const message = typeof detail === 'string'
                ? detail
                : 'Не удалось выполнить запрос (HTTP ' + response.status + ')';

            throw new Error(message);
        }

        return data;
    }

    function createTripItem(trip) {
        const item = document.createElement('li');
        item.className = 'trip';

        const info = document.createElement('div');
        info.className = 'trip__info';

        const title = document.createElement('span');
        title.className = 'trip__title';
        title.textContent = trip.title;

        const meta = document.createElement('span');
        meta.className = 'trip__meta';

        const days = trip.days === 1 ? '1 день' : trip.days + ' дня';
        meta.textContent = trip.destination + ' · ' + days;

        info.appendChild(title);
        info.appendChild(meta);

        const remove = document.createElement('button');
        remove.className = 'trip__delete';
        remove.type = 'button';
        remove.textContent = 'Удалить';
        remove.addEventListener('click', function () {
            deleteTrip(trip.id, remove);
        });

        item.appendChild(info);
        item.appendChild(remove);

        return item;
    }

    function renderTrips(trips) {
        elements.tripsList.replaceChildren();

        trips.forEach(function (trip) {
            elements.tripsList.appendChild(createTripItem(trip));
        });

        const isEmpty = trips.length === 0;

        elements.tripsEmpty.hidden = !isEmpty;
        elements.tripsList.hidden = isEmpty;
    }

    async function loadTrips() {
        const trips = await api('/trips/');
        renderTrips(Array.isArray(trips) ? trips : []);
    }

    async function deleteTrip(tripId, button) {
        clearError();

        if (!window.confirm('Удалить поездку и её бюджет?')) {
            return;
        }

        button.disabled = true;

        try {
            await api('/trips/' + encodeURIComponent(tripId), {
                method: 'DELETE'
            });

            await loadTrips();
        } catch (error) {
            showError(error.message);
        } finally {
            button.disabled = false;
        }
    }

    async function submitTrip(event) {
        event.preventDefault();

        clearError();

        const formData = new FormData(elements.tripForm);

        const payload = {
            title: String(formData.get('title') || '').trim(),
            destination: String(formData.get('destination') || '').trim(),
            days: Number(formData.get('days'))
        };

        if (!payload.title || !payload.destination) {
            showError('Заполните название и направление');
            return;
        }

        elements.submitButton.disabled = true;

        try {
            await api('/trips/', {
                method: 'POST',
                body: JSON.stringify(payload)
            });

            elements.tripForm.reset();
            await loadTrips();
        } catch (error) {
            showError(error.message);
        } finally {
            elements.submitButton.disabled = false;
        }
    }

    function prepareTelegram() {
        if (!telegram) {
            return;
        }

        telegram.ready();
        telegram.expand();

        if (typeof telegram.setHeaderColor === 'function') {
            telegram.setHeaderColor('secondary_bg_color');
        }
    }

    async function start() {
        prepareTelegram();

        if (!initData) {
            elements.authCard.hidden = false;
            elements.userName.textContent = 'Нет данных авторизации';
            return;
        }

        try {
            const profile = await api('/auth/telegram', { method: 'POST' });

            elements.userName.textContent = profile.display_name || 'Путешественник';

            if (profile.role === 'admin') {
                elements.roleBadge.textContent = 'Админ';
                elements.roleBadge.hidden = false;
            }

            elements.createCard.hidden = false;
            elements.tripsCard.hidden = false;
            elements.tripForm.addEventListener('submit', submitTrip);

            await loadTrips();
        } catch (error) {
            showError(error.message);
        }
    }

    start();
})();
